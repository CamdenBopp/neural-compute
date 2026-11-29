"""Score verbatim reuse of the visible source on each new audio task."""
import json
from pathlib import Path
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

study = Path(__file__).resolve().parent
plan = json.loads((study / "plan.json").read_text())
source = study.parent / "pilot-1/related.c"
backend = Path(plan["backend"])
assert sha(source) == plan["acquisition_reference_sha256"]
assert sha(backend) == plan["backend_sha"]
out = study / "verbatim-control"
out.mkdir()
results = []
for job in plan["jobs"]:
    spec = job["spec"]
    seed = spec["seed"]
    work = out / str(seed)
    compiled = compile_candidate(source.read_text(), "c", work, spec, backend.read_text())
    checks = []
    if compiled["ok"]:
        for index, message in enumerate(job["dev"]):
            path = work / f"development-{index}"
            execution = execute(work / "program.wasm", message, path, seed=seed)
            verdict = verify(path, spec, message, execution)
            (path / "verification.json").write_text(json.dumps(verdict) + "\n")
            checks.append(verdict["passed"])
    results.append(dict(seed=seed, compiled=compiled["ok"], development=checks))
(out / "results.json").write_text(json.dumps(results, indent=2) + "\n")
print(sum(r["compiled"] for r in results), "compiled;",
      sum(sum(r["development"]) for r in results), "messages passed")
