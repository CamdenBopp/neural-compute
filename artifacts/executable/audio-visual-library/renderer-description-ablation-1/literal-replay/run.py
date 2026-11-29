from pathlib import Path
import json
import re
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
study=out.parent
actor="audio-7101"
seed=112015
def read(path):
    return json.loads(path.read_text())
plan=read(study/"plan.json")
job=next(j for j in plan["jobs"] if j["spec"]["seed"]==seed)
s=job["spec"]
new=study/actor/"none"/str(seed)/"attempt-0"
old=study.parent/"audio-source-distillation-1/weight-transfer"/actor/"none"/str(seed)/"attempt-0"
source=(new/"candidate.c").read_text()
bad="cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 53, 0);"
good=f"cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 53, {s['bit_gap_ms']});"
assert source.count(bad)==1 and not read(new/"compilation.json")["ok"]
fixed=source.replace(bad,good)
def plain(text):
    return "".join(re.sub(r"//[^\n]*","",text).split())
assert plain(fixed)==plain((old/"candidate.c").read_text())
backend=Path(plan["backend"])
assert sha(backend)==plan["backend_sha"]
work=out/"corrected"
assert not work.exists() and compile_candidate(fixed,"c",work,s,backend.read_text())["ok"]
rows=[]
for key,phase in (("dev","development"),("sealed","sealed")):
    for i,msg in enumerate(job[key]):
        label=f"{phase}-{i}"
        case=work/label
        verdict=verify(case,s,msg,execute(work/"program.wasm",msg,case,seed=seed))
        (case/"verification.json").write_text(json.dumps(verdict)+"\n")
        ref=old/label
        def media(folder):
            return {p.name:sha(p) for p in folder.iterdir() if p.suffix==".png" or p.name in ("frames.json","text.txt")}
        rows.append(dict(message=msg,passed=verdict["passed"],matches_full_description_output=media(case)==media(ref)))
(out/"results.json").write_text(json.dumps(dict(seed=seed,failed_sha=sha(new/"candidate.c"),reference_sha=sha(old/"candidate.c"),checks=rows),indent=2)+"\n")
print([(r['passed'],r['matches_full_description_output']) for r in rows])
