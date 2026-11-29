"""Measure label-preserving codebook similarity before checkpoint evaluation."""
from pathlib import Path
import json


def edits(source, target):
    row = list(range(len(target) + 1))
    for i, x in enumerate(source, 1):
        new = [i]
        for j, y in enumerate(target, 1):
            new.append(min(new[-1] + 1, row[j] + 1, row[j-1] + (x != y)))
        row = new
    return row[-1]


def read(path):
    return json.loads(path.read_text())


root = Path(__file__).resolve().parent
jobs = read(root.parent / "width-curriculum-1/fresh-visual/plan.json")["jobs"]
rows = {j["spec"]["seed"]: {} for j in jobs}
for arm, size in (("repeated", 6), ("diverse", 24)):
    inventory = read(root / arm / "manifest.json")["inventory"]
    training = {r["task_seed"]: read(Path(r["source"]) / "spec.json")["codebook"]
                for r in inventory if r["split"] == "train"}
    assert len(training) == size
    for j in jobs:
        query = j["spec"]["codebook"]
        distances = {seed: sum(edits(book[c], query[c]) for c in "ABCD") for seed, book in training.items()}
        best = min(distances.values())
        assert best > 0
        rows[j["spec"]["seed"]][arm] = {"minimum_edits": best, "nearest_training_seeds":
                                        [seed for seed, d in distances.items() if d == best]}
(root / "codebook-coverage.json").write_text(json.dumps(rows, indent=2) + "\n")
pairs = [(r["repeated"]["minimum_edits"], r["diverse"]["minimum_edits"]) for r in rows.values()]
assert all(b <= a for a,b in pairs)
print(pairs)
