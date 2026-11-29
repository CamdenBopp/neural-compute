from pathlib import Path
import importlib.util
import json
import random
from mlx_lm.utils import load_tokenizer
from mlx_lm.tuner.datasets import ChatDataset
from executable.controller_transfer import MODEL,sha
from executable.corpus import inspect_corpus
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
from executable.runtime import execute

out=Path(__file__).resolve().parent
width=out.parent/"width-curriculum-1"
def read(p): return json.loads(p.read_text())
def save(p,v): p.write_text(json.dumps(v,indent=2)+"\n")
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
regroup=load("width_transform",width/"prepare.py").regroup
cover=load("state_probe",out.parent/"audio-source-distillation-1/state-coverage/probe.py").cover
model=read(MODEL)
tok=load_tokenizer(model["path"],eos_token_ids=read(Path(model["path"])/"config.json").get("eos_token_id"))
manifest=read(width/"corpus/manifest.json")
original=[json.loads(l) for l in (width/"corpus/train.jsonl").read_text().splitlines()]
train=[r for r in manifest["inventory"] if r["split"]=="train"]
valid=[r for r in manifest["inventory"] if r["split"]=="valid"]
assert len(original)==len(train)==6
seen=set()
def book(s): return tuple(s[k] for k in "ABCD")
for p in [width/"plan.json",width/"fresh-visual/plan.json",width/"width-count-control/plan.json"]:
    seen.update(book(r["spec"]["codebook"]) for r in read(p)["jobs"])
for r in read(width/"partitions.json"):
    seen.update(book(r[k]) for k in ("original","modified"))
backend=read(out.parent/"audio-source-distillation-1/plan.json")
backend_src=Path(backend["backend"])
assert sha(backend_src)==backend["backend_sha"]
dataset=ChatDataset(original,tok,mask_prompt=True)
def length(row):
    ids,offset=dataset.process(row)
    return [offset,len(ids)-offset]
data={"repeated":[],"diverse":[]}
inventory={"repeated":[],"diverse":[]}
pairs=[]
for rep in range(4):
    for i,(row,item) in enumerate(zip(original,train,strict=True)):
        work=Path(item["source"])
        s=read(work/"spec.json")
        source=(work/"candidate.c").read_text()
        assert sha(work/"candidate.c")==item["source_sha256"]
        template=Path(item["parent_source"]).read_text()
        assert regroup(template,s)==source
        augmented=row
        new_item=item
        if rep:
            rng=random.Random(40000+rep*100+i)
            for _ in range(5000):
                cb={k:"".join(rng.sample(w,len(w))) for k,w in s["codebook"].items()}
                if len(set(cb.values()))<4 or book(cb) in seen:continue
                new={**s,"codebook":cb,"seed":400000+rep*100+i}
                code=regroup(template,new)
                chats=[dict(m) for m in row["messages"]]
                old=json.dumps(s["codebook"],sort_keys=True)
                assert chats[1]["content"].count(old)==2
                chats[1]["content"]=chats[1]["content"].replace(old,json.dumps(cb,sort_keys=True))
                chats[-1]["content"]="```c\n"+code.rstrip()+"\n```"
                augmented={**row,"messages":chats}
                if length(augmented)==length(row):break
            else:raise ValueError("No token-matched codebook")
            seen.add(book(cb))
            dest=out/"sources"/str(new["seed"])
            assert compile_candidate(code,"c",dest,new,backend_src.read_text())["ok"]
            save(dest/"spec.json",new)
            tests=read(work/"checks.json")["messages"]+[cover(new,order) for order in ("ABCD","DCBA")]
            for n,msg in enumerate(tests):
                case=dest/str(n)
                v=verify(case,new,msg,execute(dest/"program.wasm",msg,case,seed=new["seed"]))
                save(case/"verification.json",v)
                assert v["passed"]
            new_item={**item,"source":str(dest),"source_sha256":sha(dest/"candidate.c"),"parent_source":str(work/"candidate.c"),
                      "parent_sha256":item["source_sha256"],"task_seed":new["seed"],"source_origin":"verified-within-symbol-bit-permutation"}
        for arm,target,entry in (("repeated",row,item),("diverse",augmented,new_item)):
            data[arm].append(target)
            inventory[arm].append(entry)
        pairs.append(dict(parent=s["seed"],rep=rep,diverse_seed=new_item["task_seed"],tokens=length(row)))
for arm,rows in data.items():
    dest=out/arm
    dest.mkdir(exist_ok=True)
    (dest/"train.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
    (dest/"valid.jsonl").write_bytes((width/"corpus/valid.jsonl").read_bytes())
    man=dict(train=24,valid=len(valid),inventory=inventory[arm]+valid,file_sha256={p.name:sha(p) for p in (dest/"train.jsonl",dest/"valid.jsonl")})
    save(dest/"manifest.json",man)
    inspect_corpus(dest,man)
assert len({r["messages"][-1]["content"] for r in data["diverse"]})==24
assert len({r["messages"][-1]["content"] for r in data["repeated"]})==6
save(out/"pairs.json",pairs)
