from pathlib import Path
from collections import Counter
from statistics import median
import json
import wave
import numpy as np

out=Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_text())
results={}
for root,order in ((out.parent/"held-out-stops",10),(out,18)):
    rows=read(root/"results.json")
    assert len(rows)==72
    scores={}
    for arm,field in (("mix","target"),("src","onset"),("end","donor")):
        group=[r for r in rows if r["control"]==arm]
        correct=Counter()
        checks={}
        cost={}
        for r in group:
            case=root/r["target"]/r["donor"]/arm
            fuel=read(case/"result.json")["fuel_used"]
            cost[str(case)]=fuel
            with wave.open(str(case/"audio.wav"),"rb") as wav:
                pcm=np.frombuffer(wav.readframes(wav.getnframes()),"<i2").astype(float)/32768
                samples=np.fromfile(case/"audio.f32","<f4")
                assert pcm.size==6000 and np.isfinite(samples).all() and np.max(abs(pcm-samples))<2/32768
            key=(r[field],r["rate"]) if arm!="mix" else (r["target"],r["donor"],r["rate"])
            val=(r[field]==r["nearest"],r["nearest"] in ("bee","dee","pea","key"))
            assert checks.get(key,val)==val
            checks[key]=val
            correct[r["target"]]+=int(r["correct"])
        scores[arm]=dict(intended_matches=sum(correct.values()),by_target=dict(correct),
                         own_word_matches=sum(v[0] for v in checks.values()),unique_checks=len(checks),
                         called_ee=sum(v[1] for v in checks.values()),median_fuel=median(cost.values()))
    results[order]=scores
(out/"comparison.json").write_text(json.dumps(results,indent=2)+"\n")
print(json.dumps(results,indent=2))
