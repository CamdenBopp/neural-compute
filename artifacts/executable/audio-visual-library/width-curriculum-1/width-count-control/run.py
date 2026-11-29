"""Change one word in each mixed-width codebook, keeping symbol parity and messages."""
import importlib.util
import json
import sys
from pathlib import Path
from executable.controller_transfer import sha
from executable.topology_transfer import messages, label_capacity, compile_candidate
from executable.topology_verifier import verify
from executable.runtime import execute

out=Path(__file__).resolve().parent
width=out.parent
original=width/"fresh-visual"
spec=importlib.util.spec_from_file_location("fresh_runner",original/"run.py")
runner=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
runner.out=out

def read(p):
    return json.loads(p.read_text())
def save(p,x):
    with p.open("x") as f:
        json.dump(x,f,indent=2)
        f.write("\n")
def book(s):
    return tuple(s[c] for c in "ABCD")
def prepare():
    plan=read(original/"plan.json")
    excluded={book(j["spec"]["codebook"]) for j in plan["jobs"]}
    for part in read(width/"partitions.json"):
        excluded.update(book(part[k]) for k in ("original","modified"))
    jobs=[]
    backend=Path(plan["backend"])
    assert sha(backend)==plan["backend_sha"]
    for j in plan["jobs"]:
        if j["kind"]!="neutral-variable":
            continue
        s=j["spec"]
        before=s["codebook"]
        short=[c for c in "ABCD" if len(before[c])==3]
        assert len(short)==2
        if len(jobs)%2:
            short.reverse()
        for c in short:
            after={**before,c:before[c]+"0"}
            if len(set(after.values()))==4 and book(after) not in excluded:
                break
        else:
            raise ValueError("No parity-preserving counterpart")
        excluded.add(book(after))
        new={**s,"codebook":after}
        assert sorted(map(len,after.values()))==[3,4,4,5]
        assert label_capacity(new)==label_capacity(s)==j["bound"]
        chat=messages(new,j["kind"])
        assert chat[0]==j["chat"][0]
        assert j["chat"][1]["content"].replace(json.dumps(before),json.dumps(after))==chat[1]["content"]
        row={**j,"spec":new,"chat":chat,"changed_label":c}
        jobs.append(row)
        seed=s["seed"]
        old=width/"paired-device-check"/str(seed)/"visual/candidate.c"
        source=old.read_text()
        a=", ".join(map(json.dumps,book(before)))
        b=", ".join(map(json.dumps,book(after)))
        assert source.count(a)==1
        path=out/"reference"/str(seed)
        assert compile_candidate(source.replace(a,b),"c",path,new,backend.read_text())["ok"]
        for i,msg in enumerate(j["dev"]+j["sealed"]):
            case=path/str(i)
            v=verify(case,new,msg,execute(path/"program.wasm",msg,case,seed=seed))
            save(case/"verification.json",v)
            assert v["passed"]
    assert len(jobs)==4
    save(out/"plan.json",{**plan,"jobs":jobs,"parent_sha":sha(original/"plan.json")})
def compare():
    plan=read(out/"plan.json")
    assert plan["parent_sha"]==sha(original/"plan.json")
    results={}
    for actor in plan["actors"]:
        initial={r["seed"]:r for r in read(original/actor/"results.json")}
        results[actor]=[dict(seed=r["seed"],original=initial[r["seed"]]["passed"],matched=r["passed"]) for r in read(out/actor/"results.json")]
        assert len(results[actor])==4
    save(out/"comparison.json",results)
if __name__=="__main__":
    if sys.argv[1]=="prepare":
        prepare()
    elif sys.argv[1]=="compare":
        compare()
    else:
        runner.run(sys.argv[1])
