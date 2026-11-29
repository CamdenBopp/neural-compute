import json
from pathlib import Path
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out = Path(__file__).resolve().parent
study = out.parent
def read(path):
    return json.loads(path.read_text())

visual_plan = read(study.parent / "weight-transfer-1/plan.json")
backend = Path(visual_plan["backend"])
assert sha(backend) == visual_plan["backend_sha"]
rows = []
for job in read(study / "plan.json")["jobs"]:
    audio = job["spec"]
    visual = dict(audio, modality="visual")
    seed = audio["seed"]
    trial = study / job["split"] / str(seed)
    original = trial / "attempt-0"
    source = original / "candidate.c"
    target = out / str(seed)
    compiled = compile_candidate(source.read_text(), "c", target, visual, backend.read_text())
    assert sha(source) == sha(target / "candidate.c")
    checks = []
    messages = sorted(original.glob("development-*")) + sorted(original.glob("sealed-*"))
    if (trial / "stress").exists():
        messages += sorted((trial / "stress").iterdir())
    for old in messages:
        saved = read(old / "verification.json")
        message = saved["expected"]
        left = verify(old, audio, message, read(old / "result.json"))
        assert left == saved
        label = "stress-" + old.name if old.parent.name == "stress" else old.name
        new = target / label
        right = verify(new, visual, message, execute(target / "program.wasm", message, new, seed=seed)) if compiled["ok"] else {}
        if right:
            (new / "verification.json").write_text(json.dumps(right) + "\n")
        le, re = left.get("evidence", []), right.get("evidence", [])
        comparable = bool(le) and len(le) == len(re)
        same_bits = comparable and all(all(a[k] == b[k] for k in ("encoded", "raw", "symbol_boundary"))
                                       for a, b in zip(le, re))
        error_ms = max(abs(a[k] - b[k]) for a, b in zip(le, re) for k in ("start_ms", "end_ms")) if comparable else None
        checks.append(dict(message=message, label=label, audio=left["passed"], visual=right.get("passed"),
                           max_time_error_ms=error_ms, same_bits=same_bits, events=len(le),
                           within_one_sample=comparable and error_ms <= 1000/audio["sample_rate"] + 1e-9))
    rows.append(dict(seed=seed, source_sha256=sha(source), compiled=compiled["ok"], checks=checks))
(out / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
