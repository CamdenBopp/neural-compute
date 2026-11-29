"""Check the completed paired device executions and describe their calibration."""
from pathlib import Path
import json
from statistics import median

root = Path(__file__).resolve().parent
rows = json.loads((root / "results.json").read_text())
assert len(rows) == len({r["seed"] for r in rows}) == 8
assert all(len(r["checks"]) == 6 for r in rows)
checks = [case for row in rows for case in row["checks"]]
assert all(c["visual"] and c["audio"] and c["equal_identities"] for c in checks)
maximum = max(c["max_duration_difference_ms"] for c in checks)
assert maximum <= 2.1
ratios = []
for row in rows:
    dirs = [root / str(row["seed"]) / device for device in ("visual", "audio")]
    assert (dirs[0] / "candidate.c").read_bytes() == (dirs[1] / "candidate.c").read_bytes()
    for index in range(6):
        frames, pcm = [json.loads((d / str(index) / "result.json").read_text()) for d in dirs]
        ratios.append(pcm["fuel_used"] / frames["fuel_used"])
segments = sum(c["segments"] for c in checks)
report = f"""# Matched audio and visual device check

A hand-written table-driven C controller ran through both WebAssembly backends on all eight fresh codebooks. Each pair used identical controller source, input messages and timing parameters. Each device had its own linked implementation. All 48 messages passed in both media, including the 32 sealed messages. Independent analysis of the PCM and frames recovered the same identity sequence across {segments:,} segments. The largest difference in measured segment duration between devices was {maximum:.3f} ms.

The median ratio of audio to visual Wasm fuel on the same controller and message was {median(ratios):.2f} (range {min(ratios):.2f}–{max(ratios):.2f}). This measures the executed module, including linked devices. Absolute fuel differences across media therefore include the cost of producing samples or frames.

This calibration establishes that the fresh tasks are executable under the registered limits with identical signal logic in either modality. The controller is a diagnostic written by the experimenter and is excluded from the training and prompt data. Model acquisition and cross-modal generalization have separate scores.

[All paired executions](results.json) · [Controller and decoder checks](run.py)
"""
(root / "RESULTS.md").write_text(report)
print(report)
