from pathlib import Path
import json
import sys
from executable.controller_transfer import sha
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
from executable.runtime import execute

out=Path(__file__).resolve().parent
audio=out.parent
visual=audio.parent/"fresh-visual"
actor=sys.argv[1]
def read(p):return json.loads(p.read_text())
plan=read(audio/"plan.json")
backend=Path(plan["backend"])
assert sha(backend)==plan["backend_sha"]
jobs={j["spec"]["seed"]:j for j in plan["jobs"]}
rows=[]
for r in read(visual/actor/"results.json"):
    if not r["passed"]:continue
    j=jobs[r["seed"]]
    s=j["spec"]
    source=visual/actor/str(r["seed"])/"attempt-0/candidate.c"
    work=out/actor/str(r["seed"])
    assert compile_candidate(source.read_text(),"c",work,s,backend.read_text())["ok"]
    assert sha(work/"candidate.c")==sha(source)
    cases=[]
    for i,msg in enumerate(j["dev"]+j["sealed"]):
        case=work/str(i)
        ref=audio.parent/"paired-device-check"/str(r["seed"])/"audio"/str(i)
        v=verify(case,s,msg,execute(work/"program.wasm",msg,case,seed=r["seed"]))
        (case/"verification.json").write_text(json.dumps(v)+"\n")
        cases.append(dict(message=msg,passed=v["passed"],pcm_exact=sha(case/"audio.f32")==sha(ref/"audio.f32")))
    rows.append(dict(seed=r["seed"],cases=cases))
(out/actor/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
print(sum(c['pcm_exact'] and c['passed'] for r in rows for c in r['cases']),6*len(rows))
