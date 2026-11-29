"""Probe the first fresh gain with every adjacent symbol pair at both incoming states."""
from pathlib import Path
from itertools import product
import json
from executable.runtime import execute
from executable.topology_verifier import verify

out = Path(__file__).resolve().parent
job = next(j for j in json.loads((out.parent/"plan.json").read_text())["jobs"] if j["spec"]["seed"] == 221002)
s = job["spec"]
flip = next(k for k,w in s["codebook"].items() if w.count("1") % 2)
rows = []
for actor in ("base","fixed-7101","fixed-7102"):
    binary = out.parent/actor/"221002/attempt-0/program.wasm"
    for a,b in product("ABCD",repeat=2):
        for prefix in ("",flip):
            msg = prefix+a+b
            case = out/actor/msg
            saved = case/"verification.json"
            if saved.exists():
                result = json.loads((case/"result.json").read_text())
                verdict = verify(case,s,msg,result)
                assert verdict == json.loads(saved.read_text())
            else:
                verdict = verify(case,s,msg,execute(binary,msg,case,seed=s["seed"]))
                saved.write_text(json.dumps(verdict)+"\n")
            rows.append(dict(actor=actor,message=msg,pair=a+b,incoming=int(bool(prefix)),passed=verdict["passed"],
                             seen=msg in job["dev"]+job["sealed"]))
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
for actor in ("base","fixed-7101","fixed-7102"):
    group=[r for r in rows if r["actor"]==actor]
    print(actor,sum(r["passed"] for r in group),sum(r["seen"] for r in group))
