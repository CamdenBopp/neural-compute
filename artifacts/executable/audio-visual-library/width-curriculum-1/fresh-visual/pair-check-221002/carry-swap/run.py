"""Swap only the four end-of-symbol state updates and compare emitted frames."""
from pathlib import Path
import hashlib
import json
import re
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out = Path(__file__).resolve().parent
probe = out.parent
fresh = probe.parent
def read(p):
    return json.loads(p.read_text())
def media(p):
    files = sorted([*p.glob("frame-*.png"), p/"frames.json", p/"text.txt"])
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}

plan = read(fresh/"plan.json")
job = next(j for j in plan["jobs"] if j["spec"]["seed"] == 221002)
s = job["spec"]
backend = Path(plan["backend"])
assert sha(backend) == plan["backend_sha"]
assert all(word.endswith("0") for word in s["codebook"].values())
cases = [(msg, f"{phase}-{i}") for phase,key in (("development","dev"),("sealed","sealed")) for i,msg in enumerate(job[key])]
cases += [(r["message"], None) for r in read(probe/"results.json") if r["actor"]=="base" and not r["seen"]]
assert len({m for m,_ in cases})==len(cases)==37
pattern = r"(nc_bit_pulse\(0 \^ prev_encoded_bit, cursor, 61, 83\);\s*prev_encoded_bit = )"
rows = []
for actor, reference, original, replacement in (("base","fixed-7101","0","0 ^ prev_encoded_bit"),
                                                ("fixed-7101","base","0 ^ prev_encoded_bit","0")):
    original_dir = fresh/actor/"221002/attempt-0"
    source = (original_dir/"candidate.c").read_text()
    changed, count = re.subn(pattern+re.escape(original)+";", lambda m:m[1]+replacement+";", source)
    assert count==4
    work = out/actor
    assert compile_candidate(changed,"c",work,s,backend.read_text())["ok"]
    for i,(msg,label) in enumerate(cases):
        case = work/str(i)
        verdict = verify(case,s,msg,execute(work/"program.wasm",msg,case,seed=s["seed"]))
        other = fresh/reference/"221002/attempt-0"/label if label else probe/reference/msg
        # The baseline failed development, so it never ran its sealed requests.
        if not (other/"verification.json").exists():
            other = out/"missing-reference"/reference/str(i)
            binary = fresh/reference/"221002/attempt-0/program.wasm"
            baseline = verify(other,s,msg,execute(binary,msg,other,seed=s["seed"]))
            (other/"verification.json").write_text(json.dumps(baseline)+"\n")
        matches = media(case)==media(other)
        rows.append(dict(actor=actor,message=msg,passed=verdict["passed"],identical=matches,
                         reference_passed=read(other/"verification.json")["passed"]))
        (case/"verification.json").write_text(json.dumps(verdict)+"\n")
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
for actor in ("base","fixed-7101"):
    group=[r for r in rows if r["actor"]==actor]
    print(actor, sum(r["passed"] for r in group),sum(r["identical"] for r in group),len(group))
