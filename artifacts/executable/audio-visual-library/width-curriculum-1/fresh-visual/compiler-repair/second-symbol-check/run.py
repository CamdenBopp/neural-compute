"""Replay a model repair with the already-legal pause in B restored."""
import json
from pathlib import Path
from executable.topology_transfer import compile_candidate
from executable.runtime import execute
from executable.topology_verifier import verify

out = Path(__file__).resolve().parent
study = out.parent
plan = json.loads((study / "plan.json").read_text())
job = next(j for j in plan["rows"] if (j["actor"], j["seed"]) == ("fixed-7101", 222000))
model = study / "fixed-7101/222000/compiler"
source = (model / "attempt-0/candidate.c").read_text()
prefix, branch = source.split("else if (c == 'B')")
branch, suffix = branch.split("else if (c == 'C')")
assert branch.count(", 61, 109);") == 1
candidate = prefix + "else if (c == 'B')" + branch.replace(", 61, 109);", ", 61, 29);") + "else if (c == 'C')" + suffix
compile_candidate(candidate, "c", out / "rollback", job["spec"], Path(plan["backend"]).read_text())
messages = job["dev"] + job["sealed"] + job["additional"]
results = []
for index, message in enumerate(messages):
    case = out / "rollback" / str(index)
    rendered = execute(out / "rollback/program.wasm", message, case, seed=job["seed"])
    verdict = verify(case, job["spec"], message, rendered)
    (case / "verification.json").write_text(json.dumps(verdict, indent=2))
    original = json.loads((model / "independent" / str(index) / "verification.json").read_text())
    results.append(dict(message=message, repaired=original["passed"], rollback=verdict["passed"]))
(out / "results.json").write_text(json.dumps(results, indent=2) + "\n")
print(results)
