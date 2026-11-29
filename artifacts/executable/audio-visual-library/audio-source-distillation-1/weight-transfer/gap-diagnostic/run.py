"""Counterfactual gap correction in straight-line symbol branches, preserving every pulse."""
from pathlib import Path
import json
import re
import sys
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
study=out.parent
def read(p):
    return json.loads(p.read_text())

branch=re.compile(r"if\s*\(c\s*==\s*'([ABCD])'\)\s*\{([^{}]*)\}")
pulse=re.compile(r"(nc_bit_pulse\(([01]) \^ prev_encoded_bit, cursor, (\d+), )(\d+)(\))")

def rewrite(source,spec):
    details={}
    def fix(m):
        label=m[1]
        body=m[2]
        calls=list(pulse.finditer(body))
        if not calls or body.count("nc_bit_pulse(")!=len(calls) or label in details:
            raise ValueError("Unsupported symbol branch")
        word="".join(p[2] for p in calls)
        expected=spec["codebook"][label]
        updates=[]
        for i,p in reversed(list(enumerate(calls))):
            gap=spec["symbol_gap_ms"] if i==len(calls)-1 else spec["bit_gap_ms"]
            if int(p[4])!=gap:
                body=body[:p.start(4)]+str(gap)+body[p.end(4):]
                updates.append(i)
        details[label]=dict(expected=expected,actual=word,changed_gap_indices=updates)
        return m[0][:m.start(2)-m.start()]+body+"}"
    new=branch.sub(fix,source)
    if set(details)!=set("ABCD"):
        raise ValueError("Missing straight-line branch")
    return new,details

actor=sys.argv[1]
plan=read(study/"plan.json")
backend=Path(plan["backend"])
assert sha(backend)==plan["backend_sha"]
rows=[]
root=out/actor
root.mkdir()
for j in plan["jobs"]:
    s=j["spec"]
    seed=s["seed"]
    path=study/actor/"none"/str(seed)
    original=path/"attempt-0/candidate.c"
    row=dict(seed=seed,passed=read(path/"metrics.json")["success"])
    rows.append(row)
    try:
        changed, row["symbols"]=rewrite(original.read_text(),s)
    except (FileNotFoundError,ValueError) as error:
        row["unsupported"]=str(error)
        continue
    row["applied"]=changed!=original.read_text()
    if not row["applied"]:
        continue
    work=root/str(seed)
    compiled=compile_candidate(changed,"c",work,s,backend.read_text())
    row["compiled"]=compiled["ok"]
    row["checks"]=[]
    if compiled["ok"]:
        for i,message in enumerate(j["dev"]+j["sealed"]):
            case=work/str(i)
            verdict=verify(case,s,message,execute(work/"program.wasm",message,case,seed=seed))
            (case/"verification.json").write_text(json.dumps(verdict)+"\n")
            row["checks"].append(verdict["passed"])
(root/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
