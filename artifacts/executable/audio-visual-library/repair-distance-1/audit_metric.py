"""Verify metric reproduction across both media and against archived native edit experiments."""
import json
from pathlib import Path
from executable.segment_distance import expected_segments,observed_segments,edit_distance

out=Path(__file__).resolve().parent
source=out.parent/"audio-source-distillation-1"
def read(p):
    return json.loads(p.read_text())
def measure(folder,s,msg):
    return edit_distance(expected_segments(s,msg),observed_segments(folder,s))
portable=source/"portable-source"
jobs={j["spec"]["seed"]:j for j in read(source/"plan.json")["jobs"]}
pairs=[]
for r in read(portable/"results.json"):
    j=jobs[r["seed"]]
    s=j["spec"]
    audio=source/j["split"]/str(r["seed"])
    for c in r["checks"]:
        label=c["label"]
        folder=audio/"stress"/label[7:] if label.startswith("stress-") else audio/"attempt-0"/label
        vis=portable/str(r["seed"])/label
        dist=measure(folder,s,c["message"])
        other=measure(vis,dict(s,modality="visual"),c["message"])
        assert dist==other and (dist==0)==c["audio"]==c["visual"]
        pairs.append(dict(seed=r["seed"],label=label,distance=dist))
audio=source/"audio-recall/boundary-diagnosis"
n=0
for r in read(audio/"partial-credit.json"):
    for i,c in enumerate(r["checks"]):
        case=audio/r["actor"]/f"mark-{r['mark']}-drop-{r['drop']}"/str(i)
        d=measure(case,jobs[102012]["spec"],c["message"])
        assert d==c["edit_distance"]
        n+=1
(out/"metric-audit.json").write_text(json.dumps(dict(pairs=pairs,prior_audio_cases=n),indent=2)+"\n")
print(len(pairs),n,sum(r["distance"]>0 for r in pairs))
