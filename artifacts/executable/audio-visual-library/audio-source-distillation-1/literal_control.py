"""Measure the explanatory power of literal substitution in the given audio example."""
import json
import re
from pathlib import Path
import numpy as np
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

study = Path(__file__).resolve().parent
plan = json.loads((study / "plan.json").read_text())
source = study.parent / "pilot-1/related.c"
backend = Path(plan["backend"])
assert sha(source) == plan["acquisition_reference_sha256"] and sha(backend) == plan["backend_sha"]
out = study / "literal-control"
out.mkdir()
# Match consecutive generation and state-update statements in the pinned source.
pair = re.compile(r"(nc_bit_pulse\()([01])( \^ prev_encoded_bit, cursor, )53, (?:29|83)"
                  r"(\);\s*prev_encoded_bit = )\2( \^ prev_encoded_bit;)")
rows = []
for job in plan["jobs"]:
    spec = job["spec"]
    seed = spec["seed"]
    slots = [(bit, spec["symbol_gap_ms"] if i == 3 else spec["bit_gap_ms"])
             for letter in "ABCD" for i, bit in enumerate(spec["codebook"][letter])]
    assert all(len(spec["codebook"][letter]) == 4 for letter in "ABCD")
    values = iter(slots)
    def substitute(match):
        bit, gap = next(values)
        return f'{match[1]}{bit}{match[3]}{spec["bit_ms"]}, {gap}{match[4]}{bit}{match[5]}'
    code, changes = pair.subn(substitute, source.read_text())
    assert changes == len(slots) == 16
    work = out / str(seed)
    compiled = compile_candidate(code, "c", work, spec, backend.read_text())
    rng = np.random.default_rng([13242, seed])
    messages = job["dev"] + job["sealed"]
    for n in [3, 5, 11, 15, job["bound"]]:
        while True:
            msg = "".join(rng.choice(list("ABCD"), n))
            if msg not in job["dev"] + job["sealed"]:
                messages.append(msg)
                break
    verdicts = []
    if compiled["ok"]:
        for index, message in enumerate(messages):
            path = work / f"message-{index}"
            verdict = verify(path, spec, message, execute(work / "program.wasm", message, path, seed=seed))
            (path / "verification.json").write_text(json.dumps(verdict) + "\n")
            verdicts.append(verdict["passed"])
    rows.append(dict(seed=seed, checks=verdicts, compiled=compiled["ok"],
                     passed=all(verdicts) and len(verdicts) == 11))
(out / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
print(sum(r["passed"] for r in rows), "/", len(rows), "controllers passed")
