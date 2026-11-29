from pathlib import Path
import json
import random
import sys
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
audio=out.parent
roots={"visual":audio.parent/"fresh-visual","audio":audio}
actor=sys.argv[1]
def read(p):return json.loads(p.read_text())
def save(p,data):
    with p.open("x") as f:
        json.dump(data,f,indent=2)
        f.write("\n")
def execute_case(binary,folder,spec,msg):
    verdict=verify(folder,spec,msg,execute(binary,msg,folder,seed=spec["seed"]))
    save(folder/"verification.json",verdict)
    return verdict["passed"]
rows=[]
for medium,root in roots.items():
    plan=read(root/"plan.json")
    backend=Path(plan["backend"])
    assert sha(backend)==plan["backend_sha"]
    alternate=next(k for k in roots if k!=medium)
    for j in plan["jobs"]:
        s=j["spec"]
        seed=s["seed"]
        trial=out/actor/medium/str(seed)
        trial.mkdir(parents=True)
        attempts=[]
        winner=None
        for proposed in (medium,alternate):
            src=roots[proposed]/actor/str(seed)/"attempt-0"
            attempt=trial/proposed
            source=src/"candidate.c"
            row=dict(proposal=proposed,tokens=read(src/"generation.json")["generated_tokens"],development=[])
            attempts.append(row)
            if not source.is_file():
                row["status"]="no C candidate"
                continue
            row["sha256"]=sha(source)
            if proposed==medium:
                binary=src/"program.wasm"
                if not binary.is_file():
                    row["status"]="no executable"
                    continue
            else:
                try:
                    compiled=compile_candidate(source.read_text(),"c",attempt,s,backend.read_text())
                except ValueError as e:
                    row["status"]=str(e)
                    continue
                if not compiled["ok"]:
                    row["status"]="compile failed"
                    continue
                assert sha(attempt/"candidate.c")==sha(source)
                binary=attempt/"program.wasm"
            row["development"]=[execute_case(binary,attempt/f"dev-{i}",s,msg) for i,msg in enumerate(j["dev"])]
            row["status"]="executed"
            if all(row["development"]):
                winner=proposed
                break
        save(trial/"choice.json",dict(winner=winner,attempts=attempts))
        checks=[]
        if winner:
            rng=random.Random(seed+91117)
            extra=[]
            for length in (5,13,19,j["bound"]):
                while True:
                    msg="".join(rng.choices("ABCD",k=length))
                    if msg not in j["dev"]+j["sealed"]+extra:
                        extra.append(msg)
                        break
            for i,msg in enumerate(j["sealed"]+extra):
                checks.append(execute_case(binary,trial/f"held-out-{i}",s,msg))
        rows.append(dict(seed=seed,medium=medium,winner=winner,checks=checks,attempts=attempts))
        print(medium,seed,winner,sum(checks),flush=True)
save(out/actor/"results.json",rows)
