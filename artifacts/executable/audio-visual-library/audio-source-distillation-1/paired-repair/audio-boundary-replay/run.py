from pathlib import Path
import json
import sys
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_verifier import verify
from executable.segment_distance import edit_distance,expected_segments,observed_segments

out=Path(__file__).resolve().parent
study=out.parent
actor=sys.argv[1]
def read(p):return json.loads(p.read_text())
j=next(j for j in read(study/"plan.json")["cases"] if j["actor"]==actor and j["seed"]==102012)
s=j["spec"]
baseline=study.parent/"audio-recall/boundary-diagnosis"/actor
rows=[]
for arm in ("generic","trace"):
    trial=study/actor/arm/"audio/102012/attempt-0"
    if not (trial/"program.wasm").exists():
        rows.append(dict(arm=arm,executable=False))
        continue
    for i in range(13):
        original=baseline/"mark-0-drop-0"/str(i)
        msg=read(original/"verification.json")["expected"]
        case=out/actor/arm/str(i)
        v=verify(case,s,msg,execute(trial/"program.wasm",msg,case,seed=s["seed"]))
        (case/"verification.json").write_text(json.dumps(v)+"\n")
        identical=[ref.name for ref in sorted(baseline.iterdir()) if ref.is_dir()
                   and all(sha(case/f)==sha(ref/str(i)/f) for f in ("audio.f32","audio.wav","text.txt"))]
        target=expected_segments(s,msg)
        row=dict(arm=arm,executable=True,message=msg,strict=v["passed"],matches=identical,
                 edits=edit_distance(target,observed_segments(case,s)),original_edits=edit_distance(target,observed_segments(original,s)))
        rows.append(row)
(out/actor).mkdir(exist_ok=True)
(out/actor/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
for arm in ("generic","trace"):
    g=[r for r in rows if r["arm"]==arm and r["executable"]]
    print(actor,arm,len(g),sum(r["strict"] for r in g),sum(r["edits"] for r in g),sum(r["original_edits"] for r in g),set(tuple(r["matches"]) for r in g))
