"""Score the prospectively recorded branch-position hypothesis on archived source."""
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parent
summary = {}
for actor in ("audio-7101", "audio-7102"):
    rows = json.loads((root / actor / "results.json").read_text())
    assert len(rows) == 8
    outcomes = []
    for row in rows:
        trial = root.parent / actor / "none" / str(row["seed"])
        item = {"task": row["seed"], "passed": row["passed"]}
        outcomes.append(item)
        if "symbols" not in row:
            item["unsupported"] = True
            continue
        source = (trial / "attempt-0/candidate.c").read_text()
        order = re.findall(r"if\s*\(c\s*==\s*'([ABCD])'\)", source)
        assert sorted(order) == sorted(row["symbols"]) == list("ABCD")
        item["source_order"] = order
        item["wrong_gap"] = [label for label in order if row["symbols"][label]["changed_gap_indices"]]
    counts = {label: sum(label in row.get("wrong_gap", []) for row in outcomes) for label in "ABCD"}
    summary[actor] = {"rows": outcomes, "counts": counts}
    print(actor, counts, [(r["task"], r.get("source_order", [None])[0], r.get("wrong_gap")) for r in outcomes])
(root / "position-counts.json").write_text(json.dumps(summary, indent=2) + "\n")
