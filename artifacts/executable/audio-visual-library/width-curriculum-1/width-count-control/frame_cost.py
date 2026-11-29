"""Compare accepted programs against the reference on all eight archived runs."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def compare(reference, model):
    original = read(reference / "request.json")
    generated = read(model / "request.json")
    for field in ("seed", "message", "limits", "worker_source_sha256"):
        assert generated[field] == original[field]
    for case in (reference, model):
        assert read(case / "verification.json")["passed"]
    frames = read(reference / "frames.json")
    assert frames == read(model / "frames.json")
    assert all((reference / f["file"]).read_bytes() == (model / f["file"]).read_bytes() for f in frames)
    assert (reference / "text.txt").read_bytes() == (model / "text.txt").read_bytes()
    return dict(message=original["message"], frames=len(frames),
                reference_fuel=read(reference / "execution.json")["fuel_used"],
                model_fuel=read(model / "execution.json")["fuel_used"])


rows = []
for actor, results in read(root / "comparison.json").items():
    for result in results:
        if not result["matched"]:
            continue
        seed = str(result["seed"])
        model = root / actor / seed / "attempt-0"
        ref = root / "reference" / seed
        checks = []
        names = ["development-0", "development-1", *[f"sealed-{i}" for i in range(4)]]
        for i, name in enumerate(names):
            checks.append(compare(ref / str(i), model / name))
        for i in range(2):
            checks.append(compare(root / "locality/reference" / seed / "after" / str(i),
                                  root / "locality" / actor / seed / "after" / str(i)))
        rows.append(dict(actor=actor, seed=seed, reference_bytes=(ref / "program.wasm").stat().st_size,
                         model_bytes=(model / "program.wasm").stat().st_size, cases=checks))
(root / "frame-cost.json").write_text(json.dumps(rows, indent=2) + "\n")
for r in rows:
    print(r["actor"],sum(c["frames"] for c in r["cases"]),r["model_bytes"],r["reference_bytes"],
          sum(c["model_fuel"] for c in r["cases"]),sum(c["reference_fuel"] for c in r["cases"]))
