"""Recheck retained media and frozen comparison inputs for every completed trial."""
from pathlib import Path
import json
from executable import bootstrap,verifiers

root=Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_text())
def check(source,job):
    spec=read(source/"spec.json")
    assert spec==job["spec"]
    manifest=read(source/"evaluation_manifest.json")
    scorer=bootstrap.verify if job["family"] in ("echo","oscillator") else verifiers.verify
    checks=[]
    for phase in ("development","sealed"):
        for i,msg in enumerate(manifest[phase]):
            d=source/"attempt-0"/f"{phase}-{i}"
            if d.exists():
                v=scorer(d,spec,msg,read(d/"result.json"))
                assert v==read(d/"verification.json")
                checks.append(v["passed"])
    accepted=len(checks)==len(manifest["development"])+len(manifest["sealed"]) and all(checks)
    metrics=read(source/"metrics.json")
    assert accepted==metrics["success"] and len(metrics["attempts"])==1
    return dict(accepted=accepted,checks=checks)
def audit():
    plan=read(root/"plan.json")
    output={}
    for item in plan["actors"]:
        actor=item["id"]
        rows=[]
        for job in plan["jobs"]:
            a=root/actor/"adapted"/job["name"]
            if not (a/"metrics.json").exists():
                continue
            b=root/actor/"base"/job["name"]
            left,right=[read(d/"attempt-0/generation.json") for d in (b,a)]
            assert left["adapter_weights_sha256"] is None and right["adapter_weights_sha256"]==item["adapter_sha256"]
            for key in ("prompt_token_ids","model_revision","seed","temperature","top_k","top_p"):
                assert left[key]==right[key]
            assert read(b/"evaluation_manifest.json")==read(a/"evaluation_manifest.json")
            rows.append(dict(job=job["name"],family=job["family"],base=check(b,job),adapted=check(a,job)))
        output[actor]=rows
    (root/"media-replay.json").write_text(json.dumps(output,indent=2)+"\n")
    for actor,rows in output.items():
        print(actor,len(rows),sum(r["base"]["accepted"] for r in rows),sum(r["adapted"]["accepted"] for r in rows))
if __name__=="__main__":
    audit()
