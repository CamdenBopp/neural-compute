"""Check the predicted remaining timing defect on every one- and two-symbol input."""
from itertools import product
from pathlib import Path
import json
from executable.runtime import execute
from executable.segment_distance import observed_segments,expected_segments,edit_distance
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
study=out.parent
fixed=study.parent/"audio-source-distillation-1/weight-transfer"
plan=json.loads((study/"plan.json").read_text())
job=next(j for j in plan["jobs"] if j["spec"]["seed"]==112001)
s=job["spec"]
rows=[]
for label,root in (("fixed",fixed),("mixed",study)):
    binary=root/"audio-7101/none/112001/attempt-0/program.wasm"
    for n in (1,2):
        for chars in product("ABCD",repeat=n):
            msg="".join(chars)
            case=out/label/msg
            verdict=verify(case,s,msg,execute(binary,msg,case,seed=s["seed"]))
            (case/"verification.json").write_text(json.dumps(verdict)+"\n")
            expected=expected_segments(s,msg)
            edits=edit_distance(expected,observed_segments(case,s))
            rows.append(dict(condition=label,message=msg,edits=edits,passes=verdict["passed"],
                             in_original=msg in job["dev"]+job["sealed"]))
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
for condition in ("fixed","mixed"):
    subset=[r for r in rows if r["condition"]==condition]
    print(condition,sum(r["passes"] for r in subset),sum(r["edits"] for r in subset),len(subset))
for r in rows:
    if r["condition"]=="mixed":
        assert r["edits"]==r["message"].count("A") and r["passes"]==("A" not in r["message"])
