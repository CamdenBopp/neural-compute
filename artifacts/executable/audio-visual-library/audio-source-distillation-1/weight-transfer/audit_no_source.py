"""Independently check a completed no-reference arm before the library arm finishes."""
from pathlib import Path
import json
import sys
from executable.topology_verifier import verify
from executable.controller_transfer import sha

root = Path(__file__).resolve().parent
actor = sys.argv[1]
def read(path):
    return json.loads(path.read_text())
rows = []
adapter = sha(root/"adapters"/actor/"adapters.safetensors")
for j in read(root/"plan.json")["jobs"]:
    spec = j["spec"]
    seed = spec["seed"]
    target = root/actor/"none"/str(seed)
    base = root/"base/none"/str(seed)
    assert read(base/"evaluation_manifest.json")==read(target/"evaluation_manifest.json")
    a = target/"attempt-0"
    other = base/"attempt-0"
    assert read(a/"messages.json")==read(other/"messages.json")
    gen = read(a/"generation.json")
    assert gen["adapter_weights_sha256"]==adapter
    assert gen["generated_token_ids"]==list(map(int,(a/"response.partial.txt.token_ids.jsonl").read_text().splitlines()))
    base_gen = read(other/"generation.json")
    for key in ("prompt_token_ids","max_tokens","seed","temperature","model_revision"):
        assert gen[key]==base_gen[key]
    checks = []
    for phase,key in (("development","dev"),("sealed","sealed")):
        for i,msg in enumerate(j[key]):
            p = a/f"{phase}-{i}"
            if p.exists():
                verdict = verify(p,spec,msg,read(p/"result.json"))
                assert verdict == read(p/"verification.json")
                checks.append(verdict["passed"])
    passed = len(checks)==6 and all(checks)
    assert passed == read(target/"metrics.json")["success"]
    rows.append(dict(seed=seed,width=j["kind"],base=read(base/"metrics.json")["success"],adapted=passed,checks=checks))
(root/f"{actor}-no-source.json").write_text(json.dumps(rows,indent=2)+"\n")
print([(r["seed"],r["base"],r["adapted"]) for r in rows])
