"""Test compiler-only and symbol-aware pause corrections on archived failing sources."""
from pathlib import Path
import json
import re
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
fresh=out.parent.parent
def read(p):
    return json.loads(p.read_text())
def save(p,v):
    p.write_text(json.dumps(v,indent=2)+"\n")

call=re.compile(r"(cursor\s*=\s*nc_bit_pulse\([^;()\n]*?,\s*cursor,\s*)(\d+)(,\s*)(\d+)(\);)")
branch=re.compile(r"(if\s*\(c\s*==\s*'([ABCD])'\)\s*\{)([^{}]*)(\})")
def legal(m):
    return m[1]+str(max(1,int(m[2])))+m[3]+str(max(1,int(m[4])))+m[5]

def boundary(source,spec):
    # Remove standalone fake pulses. Keep the number, identity and order of actual bits.
    source=call.sub(lambda m: "" if int(m[2])==0 else m[0],source)
    seen=[]
    def fix(m):
        seen.append(m[2])
        bits=list(call.finditer(m[3]))
        assert bits and len(bits)==m[3].count("nc_bit_pulse(")
        def gap(c):
            duration=spec["symbol_gap_ms"] if c.start()==bits[-1].start() else spec["bit_gap_ms"]
            return c[1]+c[2]+c[3]+str(duration)+c[5]
        return m[1]+call.sub(gap,m[3])+m[4]
    result=branch.sub(fix,source)
    assert sorted(seen)==list("ABCD")
    return result

plan=read(fresh/"plan.json")
backend=Path(plan["backend"])
assert sha(backend)==plan["backend_sha"]
rows=[]
for actor in ("base","fixed-7101","fixed-7102"):
    for j in plan["jobs"]:
        spec=j["spec"]
        if j["kind"]!="neutral-variable":
            continue
        seed=spec["seed"]
        origin=fresh/actor/str(seed)/"attempt-0"
        compilation=read(origin/"compilation.json")
        if compilation["ok"]:
            continue
        assert "signal_ms > 0 and gap_ms > 0" in compilation["diagnostics"]
        source=(origin/"candidate.c").read_text()
        for label,patched in (("legal",call.sub(legal,source)),("boundary",boundary(source,spec))):
            assert patched!=source
            work=out/actor/str(seed)/label
            compiled=compile_candidate(patched,"c",work,spec,backend.read_text())
            row=dict(actor=actor,seed=seed,control=label,compiled=compiled["ok"],cases=[])
            rows.append(row)
            if compiled["ok"]:
                for i,msg in enumerate(j["dev"]+j["sealed"]):
                    case=work/str(i)
                    verdict=verify(case,spec,msg,execute(work/"program.wasm",msg,case,seed=seed))
                    save(case/"verification.json",verdict)
                    row["cases"].append(verdict["passed"])
        save(out/"partial.json",rows)
assert len(rows)==16
save(out/"results.json",rows)
for r in rows:print(r["actor"],r["seed"],r["control"],r["compiled"],sum(r["cases"]))
