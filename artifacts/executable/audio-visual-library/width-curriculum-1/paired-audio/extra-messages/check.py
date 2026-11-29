"""Replay paired audio programs on the full symbol and incoming-state combinations."""
from pathlib import Path
import json
import sys
import importlib.util
from executable.runtime import execute
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
root=out.parent
lib=root.parent.parent
actor=sys.argv[1]
module=lib/"audio-source-distillation-1/state-coverage/probe.py"
m=importlib.util.spec_from_file_location("probe",module)
probe=importlib.util.module_from_spec(m)
m.loader.exec_module(probe)
def read(p): return json.loads(p.read_text())
tasks={j["spec"]["seed"]:j for j in read(root/"plan.json")["jobs"]}
rows=[]
for r in read(root/actor/"results.json"):
    seed=r["seed"]
    job=tasks[seed]
    s=job["spec"]
    program=root/actor/str(seed)/"attempt-0/program.wasm"
    msgs=[probe.cover(s,alphabet) for alphabet in ("ABCD","DCBA")]
    assert all(probe.coverage(s,[msg])==8 for msg in msgs)
    msgs.extend(c*job["bound"] for c in "ABCD")
    assert len(set(msgs))==6 and set(msgs).isdisjoint(job["dev"]+job["sealed"])
    checks=[]
    if program.exists():
        for i,msg in enumerate(msgs):
            case=out/actor/str(seed)/str(i)
            v=verify(case,s,msg,execute(program,msg,case,seed=seed))
            (case/"verification.json").write_text(json.dumps(v)+"\n")
            checks.append(v["passed"])
    rows.append(dict(seed=seed,accepted=r["passed"],messages=msgs,checks=checks))
(out/actor).mkdir(exist_ok=True)
(out/actor/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
print(actor,[(r["seed"],r["accepted"],sum(r["checks"]),len(r["checks"])) for r in rows])
