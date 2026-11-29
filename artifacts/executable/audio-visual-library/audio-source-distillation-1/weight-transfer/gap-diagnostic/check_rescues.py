"""Check every gap-only rescue on the independently prepared full-state messages."""
import json
import sys
from pathlib import Path
from executable.runtime import execute
from executable.topology_verifier import verify

study = Path(__file__).resolve().parent
target = study/sys.argv[1]
def read(path):
    return json.loads(path.read_text())
jobs = {j["seed"]:j for j in read(study.parent.parent/"state-coverage/plan.json")}
rows = []
for row in read(target/"results.json"):
    if row.get("checks") != [True]*6 or row["passed"]:
        continue
    seed = row["seed"]
    job = jobs[seed]
    case = target/str(seed)
    verdicts = []
    for i,msg in enumerate(job["messages"]):
        out = case/"state-coverage"/str(i)
        verdict = verify(out,job["spec"],msg,execute(case/"program.wasm",msg,out,seed=seed))
        (out/"verification.json").write_text(json.dumps(verdict)+"\n")
        verdicts.append(verdict["passed"])
    rows.append(dict(seed=seed,messages=job["messages"],passed=verdicts))
(target/"rescue-coverage.json").write_text(json.dumps(rows,indent=2)+"\n")
