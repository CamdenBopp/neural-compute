"""Check actual repair inputs and score paired changes on the same five new messages."""
from pathlib import Path
from collections import Counter
import json
from executable.controller_transfer import sha

out=Path(__file__).resolve().parent
def read(p): return json.loads(p.read_text())
def audit(actor):
    jobs=[j for j in read(out/"plan.json")["cases"] if j["actor"]==actor]
    reported=read(out/actor/"results.json")
    assert len(jobs)*2==len(reported)
    rows=[]
    for j in jobs:
        seed=j["seed"]
        src=Path(j["case"])/"attempt-0"
        assert sha(src/"program.wasm")==j["parent_sha"] and sha(src/"generation.json")==j["generation_sha"]
        parent=read(src/"generation.json")
        for arm in ("generic","trace"):
            trial=out/actor/arm/j["modality"]/str(seed)
            a=trial/"attempt-0"
            expected=read(src/"messages.json")+[dict(role="assistant",content=parent["text"]),dict(role="user",
                     content=j["generic"]+("\n"+j["extra"] if arm=="trace" else ""))]
            assert read(a/"messages.json")==expected
            g=read(a/"generation.json")
            for k in ("model_revision","adapter_weights_sha256","temperature","max_tokens","seed"):
                assert g[k]==parent[k]
            assert g["generated_token_ids"]==[int(t) for t in (a/"response.partial.txt.token_ids.jsonl").read_text().splitlines()]
            checks=[read(p)["passed"] for p in sorted(a.glob("*/verification.json"))]
            fresh=[read(p)["passed"] for p in sorted(trial.glob("fresh/*/verification.json"))]
            r=next(v for v in reported if (v["arm"],v["modality"],v["seed"])==(arm,j["modality"],seed))
            assert r["passed"]==(len(checks)==6 and all(checks)) and r["stress"]==fresh
            assert len(fresh)==(5 if (a/"program.wasm").exists() else 0)
            rows.append(dict(actor=actor,modality=j["modality"],seed=seed,arm=arm,accepted=r["passed"],
                             stress=fresh,generated_tokens=g["generated_tokens"],prompt_tokens=g["prompt_tokens"]))
    return rows
def run():
    rows=audit("audio-7101")+audit("audio-7102")
    observations=read(out/"fresh-distance-comparison.json")
    changes=[]
    for r in rows:
        cases=[v for v in observations if all(v[k]==r[k] for k in ("actor","modality","seed"))]
        assert len(cases)==5
        counts=[(v["parent"]["edits"],v[r["arm"]]["edits"]) for v in cases]
        if all(a is not None and b is not None for a,b in counts):
            a,b=map(sum,zip(*counts))
            changes.append(dict(**r,parent_edits=a,repair_edits=b,change="improved" if a>b else "worsened" if a<b else "unchanged"))
        else:
            changes.append(dict(**r,change="incomplete distance",comparable_messages=sum(a is not None and b is not None for a,b in counts)))
    (out/"audited-comparison.json").write_text(json.dumps(changes,indent=2)+"\n")
    for arm in ("generic","trace"):
        group=[r for r in changes if r["arm"]==arm]
        print(arm,"passed",sum(r["accepted"] for r in group),len(group),"five-message changes",Counter(r["change"] for r in group))
    return changes
if __name__=="__main__":
    import sys
    if len(sys.argv)==2:print(len(audit(sys.argv[1])))
    else:run()
