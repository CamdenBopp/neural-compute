from pathlib import Path
import hashlib
import json
import subprocess
import importlib.util
from collections import Counter, defaultdict
import numpy as np

out=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("features",out.parent.parent/"onset-controls-1/measure.py")
features=importlib.util.module_from_spec(spec)
spec.loader.exec_module(features)
words=sum(json.loads((out/"config.json").read_text())["sets"],[])
def profile(p):
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",p,"-ar","16000","-ac","1","-f","f32le","-"])
    return np.array(features.features(np.frombuffer(raw,"<f4").astype(float))["profile"])
records={(w,r):profile(out/"teacher"/str(r)/(w+".wav")) for w in words for r in (110,150,190)}
labels=[]
for w in words:
    for r in (110,190):
        winner=min(words,key=lambda k:np.mean((records[w,150]-records[k,r])**2))
        labels.append(dict(word=w,rate=r,winner=winner,correct=winner==w))
print("recorded teacher:",sum(v["correct"] for v in labels),len(labels))
rows=json.loads((out/"results.json").read_text())
assert len({(r["target"],r["donor"],r["control"],r["rate"]) for r in rows})==len(rows)==72
digests=defaultdict(set)
for r in rows:
    p=out/r["target"]/r["donor"]/r["control"]/"audio.wav"
    if r["control"] in ("src","end"):
        name=r["onset" if r["control"]=="src" else "donor"]
        digests[name].add(hashlib.sha256(p.read_bytes()).hexdigest())
assert len(digests)==8 and all(len(g)==1 for g in digests.values())
for arm in ("mix","src","end"):
    cases=[r for r in rows if r["control"]==arm]
    print(arm,"by target",dict(Counter(r["target"] for r in cases if r["correct"])))
    if arm!="mix":
        k="onset" if arm=="src" else "donor"
        dedup={(r[k],r["rate"]):r["nearest"]==r[k] for r in cases}
        print("own donor matches",sum(dedup.values()),len(dedup))
(out/"teacher-control.json").write_text(json.dumps(labels,indent=2)+"\n")
