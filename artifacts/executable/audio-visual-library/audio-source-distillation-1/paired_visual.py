"""Compare audited predictions on identical tasks across both training seeds."""
import json
from pathlib import Path

study = Path(__file__).resolve().parent
evaluation = study / "weight-transfer"
baseline = study.parent / "weight-transfer-1" / "base-audit.json"

def predictions(path):
    rows = json.loads(path.read_text())["rows"]
    result = {(row["context"], row["seed"]): row["passed"] for row in rows}
    assert len(result) == len(rows) == 16
    return result

base = predictions(baseline)
jobs = json.loads((evaluation / "plan.json").read_text())["jobs"]
width = {job["spec"]["seed"]: job["kind"] for job in jobs}
report = {}
for actor in ("audio-7101", "audio-7102"):
    adapted = predictions(evaluation / f"{actor}-audit.json")
    assert adapted.keys() == base.keys()
    groups = {}
    for context in ("none", "source"):
        for group in ["all", *sorted(set(width.values()))]:
            keys = sorted(key for key in base if key[0] == context and
                          (group == "all" or width[key[1]] == group))
            groups[f"{context}/{group}"] = {
                "tasks": len(keys),
                "base_passes": sum(base[key] for key in keys),
                "adapted_passes": sum(adapted[key] for key in keys),
                "new_wins": [seed for ctx, seed in keys if adapted[ctx, seed] and not base[ctx, seed]],
                "lost_wins": [seed for ctx, seed in keys if base[ctx, seed] and not adapted[ctx, seed]],
            }
    report[actor] = groups
(evaluation / "paired-visual.json").write_text(json.dumps(report, indent=2) + "\n")
