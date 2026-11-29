"""Compare matched visual proposals before the source-visible arm completes."""
from pathlib import Path
import json
import sys
from executable.controller_transfer import sha
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
full=out.parent/"audio-source-distillation-1/weight-transfer"
actor=sys.argv[1]
def read(p):
    return json.loads(p.read_text())
rows=[]
for job in read(out/"plan.json")["jobs"]:
    spec=job["spec"]
    seed=spec["seed"]
    old=full/actor/"none"/str(seed)
    new=out/actor/"none"/str(seed)
    ga,gb=[read(d/"attempt-0/generation.json") for d in (old,new)]
    for key in ("prompt_token_ids","model_revision","seed","temperature","max_tokens"):
        assert ga[key]==gb[key]
    assert gb["adapter_weights_sha256"]==sha(out/"adapters"/actor/"adapters.safetensors")
    assert read(old/"evaluation_manifest.json")==read(new/"evaluation_manifest.json")
    checks=[]
    for phase,key in (("development","dev"),("sealed","sealed")):
        for i,msg in enumerate(job[key]):
            d=new/"attempt-0"/f"{phase}-{i}"
            if d.exists():
                v=verify(d,spec,msg,read(d/"result.json"))
                assert v==read(d/"verification.json")
                checks.append(v["passed"])
    passed=len(checks)==6 and all(checks)
    assert passed==read(new/"metrics.json")["success"]
    rows.append(dict(seed=seed,width=job["kind"],checks=checks,generic=passed,full=read(old/"metrics.json")["success"],
                     same_response_tokens=ga["generated_token_ids"]==gb["generated_token_ids"]))
(out/f"{actor}-no-source-replay.json").write_text(json.dumps(rows,indent=2)+"\n")
print("full/generic/identical token sequences:",*[sum(r[k] for r in rows) for k in ("full","generic","same_response_tokens")])
