from pathlib import Path
import json
import sys
from executable.controller_transfer import sha
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
from executable.runtime import execute

out=Path(__file__).resolve().parent
audio=out.parent
width=audio.parent
actor=sys.argv[1]
def read(p):return json.loads(p.read_text())
plan=read(width/"fresh-visual/plan.json")
backend=Path(plan["backend"])
assert sha(backend)==plan["backend_sha"]
jobs={j["spec"]["seed"]:j for j in plan["jobs"]}
visual={r["seed"]:r["passed"] for r in read(width/"fresh-visual"/actor/"results.json")}
rows=[]
for r in read(audio/actor/"results.json"):
    if not r["passed"]:continue
    seed=r["seed"]
    j=jobs[seed]
    spec=j["spec"]
    source=audio/actor/str(seed)/"attempt-0/candidate.c"
    work=out/actor/str(seed)
    assert compile_candidate(source.read_text(),"c",work,spec,backend.read_text())["ok"] and sha(source)==sha(work/"candidate.c")
    checks=[]
    for i,msg in enumerate(j["dev"]+j["sealed"]):
        case=work/str(i)
        v=verify(case,spec,msg,execute(work/"program.wasm",msg,case,seed=seed))
        (case/"verification.json").write_text(json.dumps(v)+"\n")
        ref=width/"paired-device-check"/str(seed)/"visual"/str(i)
        def media(p):
            return {f.name:sha(f) for f in [*p.glob("frame-*.png"),p/"frames.json",p/"text.txt"]}
        checks.append(dict(message=msg,passed=v["passed"],exact=media(ref)==media(case)))
    rows.append(dict(seed=seed,visual_request_accepted=visual[seed],checks=checks))
(out/actor).mkdir(exist_ok=True)
(out/actor/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
print(actor,len(rows),sum(r["visual_request_accepted"] for r in rows),sum(c["exact"] for r in rows for c in r["checks"]))
