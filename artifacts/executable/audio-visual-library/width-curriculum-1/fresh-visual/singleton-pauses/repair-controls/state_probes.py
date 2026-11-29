"""Extend both repairs for every failed compilation to two full-state messages."""
from pathlib import Path
import json
import importlib.util
from executable.runtime import execute
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
fresh=out.parent.parent
module=fresh.parent.parent/"audio-source-distillation-1/state-coverage/probe.py"
spec=importlib.util.spec_from_file_location("state_probe",module)
probe=importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
plan=json.loads((fresh/"plan.json").read_text())
jobs={j["spec"]["seed"]:j for j in plan["jobs"]}
rows=[]
for row in json.loads((out/"results.json").read_text()):
    job=jobs[row["seed"]]
    target=job["spec"]
    msgs=[probe.cover(target,order) for order in ("ABCD","DCBA")]
    assert len(set(msgs))==2 and all(probe.coverage(target,[msg])==8 for msg in msgs)
    assert not set(msgs).intersection(job["dev"]+job["sealed"])
    work=out/row["actor"]/str(row["seed"])/row["control"]
    verdicts=[]
    if row["compiled"]:
        for j,msg in enumerate(msgs):
            case=work/"stress"/str(j)
            verdict=verify(case,target,msg,execute(work/"program.wasm",msg,case,seed=row["seed"]))
            (case/"verification.json").write_text(json.dumps(verdict)+"\n")
            verdicts.append(verdict["passed"])
    rows.append(dict(actor=row["actor"],seed=row["seed"],control=row["control"],original=row["cases"],messages=msgs,checks=verdicts))
(out/"stress.json").write_text(json.dumps(rows,indent=2)+"\n")
print([(r["actor"],r["seed"],r["control"],sum(r["original"]),sum(r["checks"])) for r in rows])
