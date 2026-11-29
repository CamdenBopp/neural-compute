from pathlib import Path
import json
import sys
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.runtime import execute
from executable.tasks import task
from executable.topology_transfer import variants,messages,acceptance,compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
width=out.parent/"width-curriculum-1"
def read(p):return json.loads(p.read_text())
def save(p,v):
    with p.open("x") as f:
        json.dump(v,f,indent=2)
        f.write("\n")
def book(s):return tuple(s["codebook"][k] for k in "ABCD")
def prepare():
    seen=set()
    for p in Path("artifacts/executable").rglob("spec.json"):
        s=read(p)
        if s.get("kind")=="invented":seen.add(book(s))
    for path in (width/"plan.json",width/"fresh-visual/plan.json",width/"width-count-control/plan.json"):
        seen.update(book(j["spec"]) for j in read(path)["jobs"])
    jobs=[]
    for kind,start in (("neutral-four",531100),("neutral-variable",532100)):
        counts={True:0,False:0}
        for seed in range(start,start+1000):
            s=variants(task("invented",seed,"visual"))[kind]
            balance=s["symbol_gap_ms"]==83
            words=book(s)
            if counts[balance]>=2 or words in seen or len({w.count("1")%2 for w in words})!=2:continue
            other=dict(s,modality="audio")
            chats={medium:messages(spec,kind) for medium,spec in (("audio",other),("visual",s))}
            a,b=[chats[m] for m in ("audio","visual")]
            diffs=[(x,y) for x,y in zip(a[1]["content"].splitlines(),b[1]["content"].splitlines(),strict=True) if x!=y]
            assert a[0]==b[0] and len(diffs)==1 and all(x.startswith("The supplied backend emits") for x in diffs[0])
            dev,sealed,limit=acceptance(s,{"audio":other,"visual":s})
            jobs.append(dict(seed=seed,kind=kind,spec=s,chat=chats,dev=dev,sealed=sealed,bound=limit))
            counts[balance]+=1
            seen.add(words)
            if sum(counts.values())==4:break
    assert len(jobs)==8
    backends={}
    for medium,dirname in (("audio","paired-audio"),("visual","fresh-visual")):
        meta=read(width/dirname/"plan.json")
        backends[medium]={k:meta[k] for k in ("backend","backend_sha")}
    adapter=width/"adapters/audio-7102"
    save(out/"plan.json",dict(jobs=jobs,backends=backends,model_sha=sha(MODEL),adapter=str(adapter),adapter_sha=sha(adapter/"adapters.safetensors")))
def run():
    p=read(out/"plan.json")
    assert p["model_sha"]==sha(MODEL) and p["adapter_sha"]==sha(Path(p["adapter"])/"adapters.safetensors")
    model=CodeModel(str(MODEL),p["adapter"])
    backends={}
    for med,v in p["backends"].items():
        path=Path(v["backend"]);assert sha(path)==v["backend_sha"]
        backends[med]=path.read_text()
    results=[]
    for job in p["jobs"]:
        seed=job["seed"]
        folder=out/str(seed)
        cache={}
        def proposal(origin,sample):
            key=(origin,sample)
            if key not in cache:
                dest=folder/"generations"/origin/("sampled" if sample else "greedy")
                dest.mkdir(parents=True)
                chat=job["chat"][origin];save(dest/"messages.json",chat)
                g=model.generate(chat,seed=seed+997 if sample else 98001,temperature=.4 if sample else 0,
                                 max_tokens=3600,stream_path=dest/"response.partial.txt")
                assert g["adapter_weights_sha256"]==p["adapter_sha"]
                save(dest/"generation.json",g)
                cache[key]=g
            return cache[key]
        for medium in ("audio","visual"):
            spec=dict(job["spec"],modality=medium)
            def attempt(origin,sample,name):
                dest=folder/medium/name;dest.mkdir(parents=True)
                g=proposal(origin,sample)
                try:
                    language,source=extract_final(g["text"])
                    compilation=compile_candidate(source,language,dest,spec,backends[medium])
                    ready=compilation["ok"]
                except ValueError as e:
                    ready=False
                    save(dest/"rejection.json",dict(error=str(e)))
                checks=[]
                if ready:
                    for i,msg in enumerate(job["dev"]):
                        case=dest/f"development-{i}"
                        v=verify(case,spec,msg,execute(dest/"program.wasm",msg,case,seed=seed))
                        save(case/"verification.json",v);checks.append(v["passed"])
                return dict(name=name,origin=origin,tokens=g["generated_tokens"],dev=checks)
            direct=attempt(medium,False,"direct")
            for policy in ("same","other"):
                attempts=[direct]
                if direct["dev"]!=[True,True]:
                    origin=medium if policy=="same" else ("visual" if medium=="audio" else "audio")
                    attempts.append(attempt(origin,True,policy+"-retry"))
                last=attempts[-1]
                winner=last["name"] if last["dev"]==[True,True] else None
                dest=folder/medium/policy;dest.mkdir()
                save(dest/"selection.json",dict(attempts=attempts,winner=winner))
                checks=[]
                if winner:
                    binary=folder/medium/winner/"program.wasm"
                    for i,msg in enumerate(job["sealed"]):
                        case=dest/f"sealed-{i}"
                        v=verify(case,spec,msg,execute(binary,msg,case,seed=seed))
                        save(case/"verification.json",v);checks.append(v["passed"])
                results.append(dict(seed=seed,kind=job["kind"],medium=medium,policy=policy,attempts=attempts,
                                    winner=winner,sealed=checks,passed=checks==[True]*4))
        save(folder/"results.json",results[-4:])
    assert len(results)==32
    save(out/"results.json",results)
if __name__=="__main__":
    {"prepare":prepare,"run":run}[sys.argv[1]]()
