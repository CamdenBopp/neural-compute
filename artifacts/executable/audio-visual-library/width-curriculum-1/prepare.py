"""Build and replay an auditable synthetic width curriculum from accepted audio programs."""
from pathlib import Path
from itertools import permutations
import json
import re
import shutil
from executable.controller_transfer import sha
from executable.topology_transfer import acceptance,compile_candidate
from executable.topology_verifier import verify
from executable.runtime import execute

out=Path(__file__).resolve().parent
lab=out.parent
audio=lab/"audio-source-distillation-1"
parent=audio/"weight-transfer/corpus"
primary=lab/"weight-transfer-1"
def read(path):
    return json.loads(path.read_text())
def save(path,value):
    with path.open("x") as f:
        json.dump(value,f,indent=2)
        f.write("\n")

branch=re.compile(r"(if \(c == '([ABCD])'\) \{\n)([^{}]+?)(        \})")
def regroup(source,spec):
    def replace(match):
        symbol=match[2]
        word=spec["codebook"][symbol]
        old=match[3].splitlines()
        assert len(old)==9 and old[0].startswith('            // "')
        comment=f'            // "{word}"'
        if "-> bits:" in old[0]:
            comment+=" -> bits: "+",".join(word)
        body=[comment]
        for i,bit in enumerate(word):
            gap=spec["symbol_gap_ms"] if i==len(word)-1 else spec["bit_gap_ms"]
            body.append(f'            cursor = nc_bit_pulse({bit} ^ prev_encoded_bit, cursor, {spec["bit_ms"]}, {gap});')
            body.append(f'            prev_encoded_bit = {bit} ^ prev_encoded_bit;')
        return match[1]+"\n".join(body)+"\n"+match[4]
    changed,n=branch.subn(replace,source)
    assert n==4
    return changed

def draw(spec,index,used):
    stream="".join(spec["codebook"][l] for l in "ABCD")
    positions=list(permutations(range(4),2))
    preferred=(index%4,(index+1)%4)
    for short,long in [preferred,*positions]:
        widths=[3 if i==short else 5 if i==long else 4 for i in range(4)]
        cursor=0
        words=[]
        for width in widths:
            words.append(stream[cursor:cursor+width])
            cursor+=width
        if len(set(words))==4 and any(w.count("1")%2 for w in words) and tuple(words) not in used:
            return dict(zip("ABCD",words))
    raise ValueError("No eligible partition")

def main():
    original=read(parent/"manifest.json")
    audio_plan=read(audio/"plan.json")
    visual_plan=read(primary/"plan.json")
    backend=Path(audio_plan["backend"])
    assert sha(backend)==audio_plan["backend_sha"]
    used={tuple(j["spec"]["codebook"][s] for s in "ABCD") for j in visual_plan["jobs"]}
    corpus=out/"corpus"
    corpus.mkdir()
    inventory=[]
    records=[]
    for split in ("train","valid"):
        old_rows=[json.loads(line) for line in (parent/f"{split}.jsonl").read_text().splitlines()]
        targets=[r for r in original["inventory"] if r["split"]==split]
        data=[]
        for i,(r,row) in enumerate(zip(targets,old_rows,strict=True)):
            seed=r["task_seed"]
            source=Path(r["source"])/"candidate.c"
            assert sha(source)==r["source_sha256"]
            spec=read(source.parent.parent/"spec.json")
            assert regroup(source.read_text(),spec)==source.read_text()
            new=dict(spec,codebook=draw(spec,i,used))
            used.add(tuple(new["codebook"].values()))
            code=regroup(source.read_text(),new)
            messages=row["messages"]
            old_book=json.dumps(spec["codebook"],sort_keys=True)
            new_book=json.dumps(new["codebook"],sort_keys=True)
            assert messages[1]["content"].count(old_book)==2
            messages[1]["content"]=messages[1]["content"].replace(old_book,new_book)
            assert messages[-1]["content"]=="```c\n"+source.read_text().rstrip()+"\n```"
            messages[-1]["content"]="```c\n"+code.rstrip()+"\n```"
            work=out/split/str(seed)
            result=compile_candidate(code,"c",work,new,backend.read_text())
            save(work/"spec.json",new)
            assert result["ok"]
            dev,sealed,bound=acceptance(new,{"fixed":spec,"mixed":new})
            probes=[*dev,*sealed,"ABCD","DCBA"]
            checks=[]
            for k,msg in enumerate(probes):
                case=work/f"message-{k}"
                v=verify(case,new,msg,execute(work/"program.wasm",msg,case,seed=seed))
                save(case/"verification.json",v)
                checks.append(v["passed"])
            save(work/"checks.json",dict(messages=probes,bound=bound,checks=checks))
            assert all(checks)
            data.append(json.dumps(row))
            inventory.append(dict(r,source=str(work),source_sha256=sha(work/"candidate.c"),
                                  source_origin="synthetic-width-regrouping",parent_source=str(source),parent_sha256=sha(source)))
            records.append(dict(split=split,seed=seed,original=spec["codebook"],modified=new["codebook"],checks=checks))
        (corpus/f"{split}.jsonl").write_text("\n".join(data)+"\n")
    (corpus/"trajectories.jsonl").write_text("".join(json.dumps(r)+"\n" for r in records))
    save(corpus/"manifest.json",dict(original,inventory=inventory,file_sha256={p.name:sha(p) for p in corpus.iterdir()},
                                    policy="Synthetic regrouping of model-authored audio targets; no on-policy credit.",
                                    parent_manifest_sha256=sha(parent/"manifest.json")))
    save(out/"partitions.json",records)
    shutil.copyfile(primary/"plan.json",out/"plan.json")
    (out/"base").symlink_to(primary/"base",target_is_directory=True)

if __name__=="__main__":
    main()
