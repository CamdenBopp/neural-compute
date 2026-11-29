"""Replay failed source-assisted proposals with only the observed state-update defect corrected."""
import json
import re
from pathlib import Path
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

study = Path(__file__).resolve().parent
plan = json.loads((study / "plan.json").read_text())
results = json.loads((study / "results.json").read_text())
out = study / "state-update-control"
out.mkdir()
backend = Path(plan["backend"])
assert sha(backend) == plan["backend_sha"]
pattern = re.compile(r"(cursor = nc_bit_pulse\(([01]) \^ prev_encoded_bit,[^;]+;\s*prev_encoded_bit = \2)(;)")
rows = []
for row, job in zip(results, plan["jobs"], strict=True):
    if row["passed"]:
        continue
    spec = job["spec"]
    seed = row["seed"]
    assert spec["seed"] == seed
    source = study / row["split"] / str(seed) / "attempt-0/candidate.c"
    code, count = pattern.subn(r"\1 ^ prev_encoded_bit\3", source.read_text())
    checks = []
    work = out / str(seed)
    if count and compile_candidate(code, "c", work, spec, backend.read_text())["ok"]:
        for index, message in enumerate(job["dev"] + job["sealed"]):
            path = work / f"message-{index}"
            verdict = verify(path, spec, message, execute(work / "program.wasm", message, path, seed=seed))
            (path / "verification.json").write_text(json.dumps(verdict) + "\n")
            checks.append(verdict["passed"])
    rows.append(dict(seed=seed, source_sha256=sha(source), updates_changed=count, checks=checks))
(out / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
