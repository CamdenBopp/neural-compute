"""Summarize strict repair outcomes alongside before/after media distance."""
from pathlib import Path
import json
import numpy as np
from executable.runtime import execute
from executable.segment_distance import edit_distance,expected_segments,observed_segments
from executable.topology_verifier import verify
from executable.verifiers import VerificationError

out=Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_text())
def measure(folder,s,msg):
    result=read(folder/"result.json")
    strict=verify(folder,s,msg,result)
    observed=None
    if result["ok"]:
        try:
            observed=observed_segments(folder,s)
        except (ValueError,VerificationError):
            pass
    return dict(strict=strict["passed"],error=strict.get("error"),edits=None if observed is None else edit_distance(expected_segments(s,msg),observed))
def compare():
    observations=[]
    for j in read(out/"plan.json")["cases"]:
        actor=j["actor"];s=j["spec"];seed=j["seed"]
        parent=Path(j["case"])/"attempt-0"
        rng=np.random.default_rng([66701,seed])
        seen=set(j["dev"]+j["sealed"]);fresh=[]
        for n in (5,8,12,17,j["bound"]):
            while True:
                msg="".join(rng.choice(list("ABCD"),n))
                if msg not in seen:
                    fresh.append(msg);seen.add(msg)
                    break
        for i,msg in enumerate(fresh):
            before=out/"fresh-parent"/actor/j["modality"]/str(seed)/str(i)
            assert not before.exists()
            execute(parent/"program.wasm",msg,before,seed=seed)
            row=dict(actor=actor,modality=j["modality"],seed=seed,message=msg,parent=measure(before,s,msg))
            for arm in ("generic","trace"):
                trial=out/actor/arm/j["modality"]/str(seed)
                assert (trial/"metrics.json").exists()
                if (trial/"attempt-0/program.wasm").exists():
                    case=trial/"fresh"/str(i)
                    assert read(case/"verification.json")["expected"]==msg
                    row[arm]=measure(case,s,msg)
                    assert row[arm]["strict"]==read(case/"verification.json")["passed"]
                else:
                    row[arm]=dict(strict=False,edits=None,error="no executable")
            observations.append(row)
    (out/"fresh-distance-comparison.json").write_text(json.dumps(observations,indent=2)+"\n")
if __name__=="__main__":
    compare()
