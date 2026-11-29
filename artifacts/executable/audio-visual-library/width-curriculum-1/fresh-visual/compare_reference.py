"""Independently compare every emitted frame and timestamp with a native reference run."""
import json
import sys
from pathlib import Path
from collections import Counter
from PIL import Image

root=Path(__file__).resolve().parent
actor=sys.argv[1]
def read(p):
    return json.loads(p.read_text())
def first_difference(actual,ref):
    a=read(actual/"frames.json")
    b=read(ref/"frames.json")
    for i,(x,y) in enumerate(zip(a,b)):
        time=x["timestamp_ms"]!=y["timestamp_ms"]
        with Image.open(actual/x["file"]) as candidate,Image.open(ref/y["file"]) as expectation:
            xp,yp=candidate.convert("RGBA"),expectation.convert("RGBA")
            pixels=xp.size!=yp.size or xp.tobytes()!=yp.tobytes()
        if time or pixels:
            kinds=[key for key,val in (("time",time),("pixels",pixels)) if val]
            return dict(frame=i,kind="+".join(kinds),expected_ms=y["timestamp_ms"],actual_ms=x["timestamp_ms"])
    if len(a)!=len(b):
        return dict(frame=min(len(a),len(b)),kind="frame count",expected=len(b),actual=len(a))
    if (actual/"text.txt").read_bytes()!=(ref/"text.txt").read_bytes():
        return dict(kind="completion text")
    return None

rows=[]
for job in read(root/"plan.json")["jobs"]:
    seed=job["spec"]["seed"]
    path=root/actor/str(seed)
    metrics=read(path/"metrics.json")
    cases=[]
    for i,msg in enumerate(job["dev"]+job["sealed"]):
        ref=root.parent/"paired-device-check"/str(seed)/"visual"/str(i)
        assert read(ref/"request.json")["message"]==msg and read(ref/"verification.json")["passed"]
        label=f"development-{i}" if i<2 else f"sealed-{i-2}"
        actual=path/"attempt-0"/label
        if (actual/"verification.json").exists():
            assert read(actual/"request.json")["message"]==msg
            cases.append(dict(message=msg,strict=read(actual/"verification.json")["passed"],
                              first_difference=first_difference(actual,ref)))
    rows.append(dict(seed=seed,accepted=metrics["success"],checks=cases))
assert len(rows)==8
(root/f"{actor}-reference-frames.json").write_text(json.dumps(rows,indent=2)+"\n")
print(actor,Counter((c["strict"],c["first_difference"]["kind"] if c["first_difference"] else "exact") for r in rows for c in r["checks"]))
