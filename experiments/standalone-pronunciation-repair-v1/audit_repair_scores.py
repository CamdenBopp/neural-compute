"""Recompute the released repair counts from anonymized case decisions."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "evidence"


def load(experiment, name):
    return json.loads((ROOT / experiment / name).read_text())


def require(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected}, got {actual}")


medial = "standalone-medial-repair-1"
cases = load(medial, "case-outcomes.json")
report = load(medial, "scores.json")
eligible = [r for r in cases if r["verified_planted"]]
require(len(eligible), report["eligible"], "Verified substitutions")
for arm in ("routed-phone", "oracle-phone", "cross-routed", "cross-oracle", "whole-word"):
    require(sum(r["intended"][arm] for r in eligible), report["arms"][arm]["recoveries"], arm)

spontaneous = "spontaneous-word-repair-1"
cases = load(spontaneous, "case-outcomes.json")
report = load(spontaneous, "scores.json")
for cohort, results in report.items():
    rows = [r for r in cases if r["cohort"] == cohort]
    require(len(rows), results["total"], cohort)
    require(sum(r["both_wrong"] for r in rows), results["twice_wrong"], f"{cohort} misses")
    require(sum(r["same_wrong"] for r in rows), results["same_wrong"], f"{cohort} agreed misreads")
    for arm, row in results["variants"].items():
        gains = sum(r["both_wrong"] and r["intended"][arm] for r in rows)
        losses = sum(r["intended"]["baseline"] and not r["intended"][arm] for r in rows)
        require(gains, row["recovered"], f"{cohort} {arm} recoveries")
        require(losses, row["lost_correct"], f"{cohort} {arm} regressions")
print("Verified controlled and spontaneous repair counts.")
