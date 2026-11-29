from pathlib import Path
import json
import re
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
study=out.parent.parent
def read(p):
    return json.loads(p.read_text())
plan=read(study/"plan.json")
job=next(j for j in plan["jobs"] if j["spec"]["seed"]==102012)
spec=job["spec"]
backend=Path(plan["backend"])
assert sha(backend)==plan["backend_sha"]
msgs=job["dev"]+job["sealed"]+[read(study/"valid/102012/stress"/str(i)/"verification.json")["expected"] for i in range(5)]
branch=re.compile(r"(if \(c == '([ABCD])'\) \{)([^{}]*)(\})")
pulse=re.compile(r"(nc_bit_pulse\(([01]) \^ prev_encoded_bit, cursor, 61, )(\d+)(\))")
tail=re.compile(r"(?m)^[ \t]*cursor = nc_bit_pulse\(0, cursor, 61, 109\);[^\n]*$")
rows=[]
for actor in ("audio-7101","audio-7102"):
    trial=out.parent/actor/"valid/102012"
    original=trial/"attempt-0/candidate.c"
    source=original.read_text()
    probes=msgs+[read(trial/"recall-state-coverage"/str(i)/"verification.json")["expected"] for i in range(2)]
    assert len(probes)==len(set(probes))==13
    for mark in (False,True):
        for drop in (False,True):
            def change(m):
                body=m[3]
                calls=list(pulse.finditer(body))
                assert "".join(p[2] for p in calls)==spec["codebook"][m[2]]
                assert len(calls)==4 and all(int(p[3])==spec["bit_gap_ms"] for p in calls)
                if mark:
                    last=calls[-1]
                    body=body[:last.start(3)]+str(spec["symbol_gap_ms"])+body[last.end(3):]
                return m[1]+body+m[4]
            code,n=branch.subn(change,source)
            assert n==4 and len(tail.findall(code))==1
            if drop:
                code=tail.sub("        /* Trailing signal omitted in this diagnostic. */",code)
            case=out/actor/f"mark-{int(mark)}-drop-{int(drop)}"
            assert not case.exists()
            assert compile_candidate(code,"c",case,spec,backend.read_text())["ok"]
            checks=[]
            for i,msg in enumerate(probes):
                folder=case/str(i)
                v=verify(folder,spec,msg,execute(case/"program.wasm",msg,folder,seed=spec["seed"]))
                (folder/"verification.json").write_text(json.dumps(v)+"\n")
                checks.append(v["passed"])
            rows.append(dict(actor=actor,mark=mark,drop=drop,checks=checks,source_sha256=sha(original),candidate_sha256=sha(case/"candidate.c")))
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
print([(r["actor"],r["mark"],r["drop"],sum(r["checks"])) for r in rows])
