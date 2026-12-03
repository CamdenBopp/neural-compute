"""Paired source-level sensitivity analysis of the released rank selector."""
from collections import Counter, defaultdict
import json
from math import comb
from pathlib import Path
import tempfile

import numpy as np


def run():
    root = Path(__file__).resolve().parents[1] / "artifacts/growing-coordinates"
    rows = json.loads((root / "measurement-nominations-k5l0zfbm/results.json").read_text())
    directory = Path(tempfile.mkdtemp(prefix="repair-source-audit-", dir=root))
    report = {}
    for layout in ("parallel", "offcenter", "near", "pooled"):
        by_source = defaultdict(list)
        for row in rows:
            if layout != "pooled" and row["layout"] != layout:
                continue
            ranked, baseline = (row["outcomes"][key] for key in ("percentile", "error"))
            by_source[row["source"]].append([
                ranked["selected"][0] - baseline["selected"][0],
                ranked["selected"][1] - baseline["selected"][1],
                ranked["ceiling"] - baseline["ceiling"],
            ])
        assert len(by_source) == 18
        assert all(len(v) == (6 if layout == "pooled" else 2) for v in by_source.values())
        totals = {key: np.sum(value, axis=0).tolist() for key, value in sorted(by_source.items())}
        scores = np.asarray(list(totals.values()))
        metrics = {}
        for column, name in enumerate(("10Hz", "25Hz", "shortlist_ceiling_10Hz")):
            delta = scores[:, column]
            wins, losses = int(sum(delta > 0)), int(sum(delta < 0))
            n = wins + losses
            p = min(1., 2 * sum(comb(n, i) for i in range(min(wins, losses) + 1)) / 2**n)
            metrics[name] = dict(gain=int(delta.sum()), wins=wins, losses=losses,
                                 ties=len(delta)-n, sign_test_two_sided=p,
                                 histogram=dict(sorted(Counter(map(int, delta)).items())))
        report[layout] = dict(metrics=metrics, paired_source_differences=totals)
    (directory / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(directory)
    for layout, data in report.items():
        print(layout, data["metrics"])


if __name__ == "__main__":
    run()
