"""Transfer the three unchanged symbols' source across two generated programs."""
import json
from pathlib import Path
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out = Path(__file__).resolve().parent
root = out.parent
actor = "mixed-7101"
seed = 222012
marker = "else if (c == 'D')"


def read(path):
    return json.loads(path.read_text())


roots = [root.parent / "fresh-visual", root]
plans = [read(p / "plan.json") for p in roots]
jobs = [next(j for j in plan["jobs"] if j["spec"]["seed"] == seed) for plan in plans]
assert jobs[0]["spec"]["codebook"]["D"] + "0" == jobs[1]["spec"]["codebook"]["D"]
sources = [(p / actor / str(seed) / "attempt-0/candidate.c").read_text() for p in roots]
assert all(s.count(marker) == 1 for s in sources)
parts = [s.split(marker) for s in sources]
probes = read(root / "locality" / actor / "results.json")
messages = jobs[0]["dev"] + jobs[0]["sealed"] + [r["message"] for r in probes if r["seed"] == seed]
assert len(set(messages)) == len(messages) == 8 and jobs[0]["dev"] == jobs[1]["dev"] and jobs[0]["sealed"] == jobs[1]["sealed"]
rows = []
for target, job in enumerate(jobs):
    case = out / ("original" if target == 0 else "revised")
    candidate = marker.join([parts[1-target][0], parts[target][1]])
    assert compile_candidate(candidate, "c", case, job["spec"], Path(plans[target]["backend"]).read_text())["ok"]
    for i, msg in enumerate(messages):
        folder = case / str(i)
        result = execute(case / "program.wasm", msg, folder, seed=seed)
        verdict = verify(folder, job["spec"], msg, result)
        (folder / "verification.json").write_text(json.dumps(verdict, indent=2) + "\n")
        rows.append(dict(target=case.name, message=msg, passed=verdict["passed"]))
(out / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
for name in ("original", "revised"):
    print(name, sum(r["passed"] for r in rows if r["target"] == name), "/8")
