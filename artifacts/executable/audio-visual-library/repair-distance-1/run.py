from pathlib import Path
import json
import numpy as np
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.segment_distance import expected_segments,observed_segments,edit_distance
from executable.topology_verifier import verify
from executable.verifiers import VerificationError

out=Path(__file__).resolve().parent
lab=out.parent
parent=lab/"two-stage-1"
repair=lab/"symbol-repair-1"
def read(path):
    return json.loads(path.read_text())
def save(path,v):
    with path.open("x") as f:
        json.dump(v,f,indent=2)
        f.write("\n")
def score(folder,s,msg,result):
    v=verify(folder,s,msg,result)
    expected=expected_segments(s,msg)
    row=dict(message=msg,passed=v["passed"],segments=len(expected),edits=None)
    if not result["ok"]:
        return dict(row,error=result["error"])
    try:
        observed=observed_segments(folder,s)
    except (ValueError,VerificationError) as err:
        return dict(row,error=str(err))
    row["edits"]=edit_distance(expected,observed)
    if v["passed"]:
        assert row["edits"]==0
    return row

jobs={j["spec"]["seed"]:j for j in read(parent/"plan.json")["jobs"]}
cases=read(repair/"plan.json")["cases"]
plan=[]
for case in cases:
    arm=case["parent_arm"]
    seed=case["seed"]
    j=jobs[seed]
    rejected=set(j["dev"]+j["sealed"])
    for p in repair.glob(f"*/{arm}-{seed}/fresh/*/verification.json"):
        rejected.add(read(p)["expected"])
    rng=np.random.default_rng([88013,seed])
    fresh=[]
    for n in (3,5,8,11,15,j["bound"]):
        while True:
            msg="".join(rng.choice(list("ABCD"),n))
            if msg not in rejected:
                rejected.add(msg)
                fresh.append(msg)
                break
    plan.append(dict(seed=seed,parent=arm,dev=j["dev"],fresh=fresh))
save(out/"plan.json",plan)
rows=[]
for j in plan:
    seed=j["seed"]
    arm=j["parent"]
    s=jobs[seed]["spec"]
    for condition in ("parent","control","feedback"):
        source=parent/arm/str(seed) if condition=="parent" else repair/condition/f"{arm}-{seed}"
        attempt=source/"attempt-0"
        assert read(source/"spec.json")==s
        module=attempt/"program.wasm"
        row=dict(seed=seed,parent=arm,condition=condition,development=[],fresh=[],compiled=module.exists())
        rows.append(row)
        if not module.exists():
            continue
        row["module_sha256"]=sha(module)
        for i,msg in enumerate(j["dev"]):
            folder=attempt/f"development-{i}"
            v=score(folder,s,msg,read(folder/"result.json"))
            assert v["passed"]==read(folder/"verification.json")["passed"]
            row["development"].append(v)
        for i,msg in enumerate(j["fresh"]):
            folder=out/f"{arm}-{seed}"/condition/str(i)
            v=score(folder,s,msg,execute(module,msg,folder,seed=seed))
            save(folder/"distance.json",v)
            row["fresh"].append(v)
save(out/"results.json",rows)
