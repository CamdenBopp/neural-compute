import json
from pathlib import Path
from itertools import product
from executable.runtime import execute
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
study=out.parent
fixed=study.parent/"audio-source-distillation-1/weight-transfer"
j=next(j for j in json.loads((study/"plan.json").read_text())["jobs"] if j["spec"]["seed"]==113001)
s=j["spec"]
rows=[]
for label,root in (("fixed",fixed),("mixed",study)):
    binary=root/"audio-7102/none/113001/attempt-0/program.wasm"
    toggle=next(w for w,bits in s["codebook"].items() if bits.count("1")%2)
    for pair in map("".join,product("ABCD",repeat=2)):
        for prefix in ("",toggle):
            msg=prefix+pair
            d=out/label/msg
            v=verify(d,s,msg,execute(binary,msg,d,seed=s["seed"]))
            (d/"verification.json").write_text(json.dumps(v)+"\n")
            rows.append(dict(condition=label,message=msg,seen=msg in j["dev"]+j["sealed"],passed=v["passed"]))
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
for label in ("fixed","mixed"):
    g=[r for r in rows if r["condition"]==label and not r["seen"]]
    print(label,sum(r["passed"] for r in g),len(g))
