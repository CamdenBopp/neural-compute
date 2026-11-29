from itertools import product
from pathlib import Path
import json
from executable.runtime import execute
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
fresh=out.parent
def read(p):
    return json.loads(p.read_text())
results=read(fresh/"mixed-7102/results.json")
gained={r["seed"] for r in results if r["kind"]=="neutral-variable" and r["passed"]}
rows=[]
for j in read(fresh/"plan.json")["jobs"]:
    s=j["spec"]
    if s["seed"] not in gained:
        continue
    seed=s["seed"]
    flip=next(label for label,word in s["codebook"].items() if word.count("1")%2)
    msgs={prefix+"".join(pair) for pair in product("ABCD",repeat=2) for prefix in ("",flip)}
    assert len(msgs)==32
    msgs.update(c*j["bound"] for c in "ABCD")
    msgs.difference_update(j["dev"]+j["sealed"])
    for i,msg in enumerate(sorted(msgs)):
        case=out/str(seed)/str(i)
        binary=fresh/"mixed-7102"/str(seed)/"attempt-0/program.wasm"
        v=verify(case,s,msg,execute(binary,msg,case,seed=seed))
        (case/"verification.json").write_text(json.dumps(v)+"\n")
        rows.append(dict(seed=seed,message=msg,passed=v["passed"]))
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
for seed in sorted(gained):
    g=[r for r in rows if r["seed"]==seed]
    print(seed,len(g),sum(r["passed"] for r in g))
