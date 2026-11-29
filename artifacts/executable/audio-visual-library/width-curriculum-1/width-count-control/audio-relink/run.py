"""Relink every accepted revised visual controller and its reference to PCM."""
from pathlib import Path
import json
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify


def read(path):
    return json.loads(path.read_text())


out = Path(__file__).resolve().parent
root = out.parent
backend = read(root.parent / "paired-audio/plan.json")
assert sha(Path(backend["backend"])) == backend["backend_sha"]
jobs = {j["spec"]["seed"]: j for j in read(root / "plan.json")["jobs"]}
rows = []
for group in read(root / "frame-cost.json"):
    seed = int(group["seed"])
    spec = {**jobs[seed]["spec"], "modality": "audio"}
    controller = root / group["actor"] / str(seed) / "attempt-0/candidate.c"
    reference = root / "reference" / str(seed) / "candidate.c"
    results = []
    for name, source in (("model", controller), ("reference", reference)):
        work = out / group["actor"] / name
        ok = compile_candidate(source.read_text(), "c", work, spec, Path(backend["backend"]).read_text())
        assert ok["ok"] and sha(source) == sha(work / "candidate.c")
        side = []
        for i, test in enumerate(group["cases"]):
            case = work / str(i)
            msg = test["message"]
            run = execute(work / "program.wasm", msg, case, seed=seed)
            verdict = verify(case, spec, msg, run)
            (case / "verification.json").write_text(json.dumps(verdict) + "\n")
            side.append(dict(message=msg, passed=verdict["passed"], samples=run["counts"]["audio_samples"],
                             pcm=sha(case / "audio.f32"), wav=sha(case / "audio.wav")))
        results.append(side)
    for model, ref in zip(*results, strict=True):
        assert model["message"] == ref["message"] and ref["passed"]
        rows.append(dict(seed=seed, actor=group["actor"], **model, exact_reference=model == ref))
(out / "results.json").write_text(json.dumps(rows,indent=2) + "\n")
print(len(rows),sum(r["exact_reference"] for r in rows),sum(r["samples"] for r in rows))
