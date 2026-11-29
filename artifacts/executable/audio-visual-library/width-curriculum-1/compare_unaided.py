"""Compare first-attempt results and decoded development errors on matched trained models."""
import json
import sys
from pathlib import Path
from executable.controller_transfer import sha
from executable.segment_distance import expected_segments,observed_segments,edit_distance
from executable.topology_verifier import verify
from executable.verifiers import VerificationError

out=Path(__file__).resolve().parent
actor=sys.argv[1]
fixed=out.parent/"audio-source-distillation-1/weight-transfer"
def read(path):
    return json.loads(path.read_text())
rows=[]
for j in read(out/"plan.json")["jobs"]:
    s=j["spec"]
    row=dict(seed=s["seed"],kind=j["kind"])
    logs=[]
    for root,condition in ((fixed,"fixed"),(out,"mixed")):
        trial=root/actor/"none"/str(s["seed"])
        attempt=trial/"attempt-0"
        generation=read(attempt/"generation.json")
        assert generation["adapter_weights_sha256"]==sha(root/"adapters"/actor/"adapters.safetensors")
        logs.append((read(trial/"evaluation_manifest.json"),generation["prompt_token_ids"],generation["temperature"],generation["max_tokens"]))
        stage="format"
        if (attempt/"compilation.json").exists():
            stage="media" if read(attempt/"compilation.json")["ok"] else "compile"
        cases=[]
        for phase,key in (("development","dev"),("sealed","sealed")):
            for i,msg in enumerate(j[key]):
                case=attempt/f"{phase}-{i}"
                if not case.exists():
                    continue
                verdict=verify(case,s,msg,read(case/"result.json"))
                assert verdict==read(case/"verification.json")
                rec=dict(phase=phase,message=msg,passed=verdict["passed"])
                if phase=="development":
                    try:
                        target=expected_segments(s,msg)
                        rec.update(edits=edit_distance(target,observed_segments(case,s)),target_segments=len(target))
                    except VerificationError as err:
                        rec["error"]=str(err)
                cases.append(rec)
        success=len(cases)==6 and all(c["passed"] for c in cases)
        assert success==read(trial/"metrics.json")["success"]
        row[condition]=dict(stage=stage,passed=success,cases=cases)
    assert logs[0]==logs[1]
    rows.append(row)
(out/f"{actor}-unaided-comparison.json").write_text(json.dumps(rows,indent=2)+"\n")
for r in rows:
    def summarize(k):
        v=r[k]
        return (v["stage"],v["passed"],[c.get("edits") for c in v["cases"] if c["phase"]=="development"])
    print(r["seed"],summarize("fixed"),summarize("mixed"))
