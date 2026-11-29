"""Check what the timing distance omits using isolated copies of a verified controller."""
from pathlib import Path
import json
import re
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.segment_distance import expected_segments,observed_segments,edit_distance
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent/"degenerate-controls"
out.mkdir()
study=out.parent.parent/"audio-source-distillation-1"
def read(p):
    return json.loads(p.read_text())
seed=102010
plan=read(study/"plan.json")
job=next(j for j in plan["jobs"] if j["spec"]["seed"]==seed)
s=job["spec"]
backend=Path(plan["backend"])
assert sha(backend)==plan["backend_sha"]
trial=study/f"audio-recall/audio-7101/valid/{seed}"
source=(trial/"attempt-0/candidate.c").read_text()
messages=job["dev"]+job["sealed"]+[read(trial/"stress"/str(i)/"verification.json")["expected"] for i in range(5)]
zero,n=re.subn(r"nc_bit_pulse\([01] \^ prev_encoded_bit,", "nc_bit_pulse(0,",source)
assert n==16
short,n=re.subn(r"(nc_bit_pulse\([^;\n]*, )"+str(s["symbol_gap_ms"])+r"(\);)",lambda m:m[1]+str(s["bit_gap_ms"])+m[2],source)
assert n==4
# Omit the final marker; do not alter PCM samples or the linked renderer.
unfinished,n=re.subn(r"(?m)^\s*(?:cursor = )?nc_finish_sequence\(cursor\);", "",source)
assert n==1
rows=[]
for label,code in (("unchanged",source),("fixed_carrier",zero),("short_gaps",short),("no_finish",unfinished)):
    work=out/label
    assert compile_candidate(code,"c",work,s,backend.read_text())["ok"]
    cases=[]
    for i,msg in enumerate(messages):
        case=work/str(i)
        result=execute(work/"program.wasm",msg,case,seed=seed)
        v=verify(case,s,msg,result)
        expected=expected_segments(s,msg)
        observed=observed_segments(case,s)
        edits=edit_distance(expected,observed)
        cases.append(dict(message=msg,strict=v["passed"],edits=edits,segments=len(expected),error=v.get("error")))
    rows.append(dict(control=label,cases=cases,passes=sum(c["strict"] for c in cases),
                     edits=sum(c["edits"] for c in cases),segments=sum(c["segments"] for c in cases)))
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
print([(r["control"],r["passes"],r["edits"],r["segments"]) for r in rows])
