"""Measure pause placement for singleton messages from fresh variable-width programs."""
from pathlib import Path
from collections import Counter
import json
import sys
from executable.runtime import execute
from executable.segment_distance import observed_segments
from executable.topology_verifier import verify
from executable.verifiers import VerificationError

out=Path(__file__).resolve().parent
parent=out.parent
actor=sys.argv[1]
def read(p):
    return json.loads(p.read_text())
def write(p,data):
    p.write_text(json.dumps(data,indent=2)+"\n")
rows=[]
for job in read(parent/"plan.json")["jobs"]:
    if job["kind"]!="neutral-variable":
        continue
    s=job["spec"]
    path=parent/actor/str(s["seed"])
    metrics=read(path/"metrics.json")
    binary=path/"attempt-0/program.wasm"
    for label,word in s["codebook"].items():
        r=dict(seed=s["seed"],symbol=label,word=word,accepted=metrics["success"])
        rows.append(r)
        if not binary.is_file():
            r["status"]="no executable"
            continue
        case=out/actor/str(s["seed"])/label
        result=execute(binary,label,case,seed=s["seed"])
        verdict=verify(case,s,label,result)
        write(case/"verification.json",verdict)
        r["strict"]=verdict["passed"]
        try:
            events=observed_segments(case,s)
        except VerificationError as e:
            r.update(status="unreadable",error=str(e))
            continue
        if len(events)!=2*len(word) or any((identity==2)!=(i%2==1) for i,(identity,length) in enumerate(events)):
            r.update(status="count or order mismatch",events=events)
            continue
        gaps=[duration for identity,duration in events if identity==2]
        measured=["long" if abs(g-s["symbol_gap_ms"])<=2.1 else "short" if abs(g-s["bit_gap_ms"])<=2.1 else "other" for g in gaps]
        r.update(status="aligned",measured=measured)
        if len(word)==4:
            continue
        policies={"final":[len(word)],"fourth":[4],"none":[]}
        r["fits"]=[name for name,positions in policies.items()
                   if measured==["long" if i in positions else "short" for i in range(1,len(word)+1)]]
assert len(rows)==16
(out/actor).mkdir(exist_ok=True)
write(out/actor/"results.json",rows)
print(actor,Counter(r["status"] for r in rows),Counter(tuple(r["fits"]) for r in rows if "fits" in r))
