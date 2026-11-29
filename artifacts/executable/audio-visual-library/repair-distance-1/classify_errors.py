"""Diagnose complete saved signals under positional alignment with alternating gaps."""
from collections import Counter
import json
from pathlib import Path

from executable.segment_distance import expected_segments, observed_segments

from executable.verifiers import VerificationError

root = Path(__file__).resolve().parent
lab = root.parent
def read(path):
    return json.loads(path.read_text())

def classify(case, spec, message):
    expected = expected_segments(spec, message)
    try:
        observed = observed_segments(case, spec)
    except VerificationError as error:
        return f"invalid signal: {error}"
    if len(expected) != len(observed):
        return "different segment count"
    if any((kind == 2) != (actual == 2) for (kind, _), (actual, _) in zip(expected, observed)):
        return "different pulse/gap order"
    identity = any(kind != actual for (kind, _), (actual, _) in zip(expected, observed))
    timing = any(abs(duration - measured) > 2.1 for (_, duration), (_, measured) in zip(expected, observed))
    return {(False, False): "matched signal", (True, False): "identity only",
            (False, True): "timing only", (True, True): "identity and timing"}[identity, timing]

study = lab / "audio-source-distillation-1"
audio_job = next(job for job in read(study / "plan.json")["jobs"] if job["spec"]["seed"] == 102010)
controls = {}
for control in read(root / "degenerate-controls/results.json"):
    name = control["control"]
    entries = [classify(root / "degenerate-controls" / name / str(i), audio_job["spec"], row["message"])
               for i, row in enumerate(control["cases"])]
    controls[name] = dict(Counter(entries))
assert controls == {"unchanged": {"matched signal": 11}, "no_finish": {"matched signal": 11},
                    "fixed_carrier": {"identity only": 11}, "short_gaps": {"timing only": 11}}
rows = []
for condition, directory in [("full", study / "weight-transfer"), ("generic", lab / "renderer-description-ablation-1")]:
    for actor in ("audio-7101", "audio-7102"):
        for task in sorted((directory / actor / "none").glob("*")):
            spec = read(task / "spec.json")
            verdicts = []
            for archive in sorted((task / "attempt-0").glob("development-*/verification.json")):
                case = archive.parent
                verdict = read(archive)
                message = read(case / "request.json")["message"]
                status = classify(case, spec, message)
                entry = dict(message=message, strict=verdict["passed"], signal=status)
                if status == "timing only":
                    expected = expected_segments(spec, message)
                    observed = observed_segments(case, spec)
                    errors = Counter()
                    substitutions = Counter()
                    for (kind, duration), (_, measured) in zip(expected, observed):
                        if abs(duration - measured) > 2.1:
                            phase = "pulse" if kind != 2 else "symbol gap" if duration == spec["symbol_gap_ms"] else "bit gap"
                            errors[phase] += 1
                            if kind == 2:
                                alternate = spec["bit_gap_ms"] if phase == "symbol gap" else spec["symbol_gap_ms"]
                                substitutions["other requested gap" if abs(alternate - measured) <= 2.1 else "other duration"] += 1
                    entry["timing_errors"] = dict(errors)
                    entry["gap_substitutions"] = dict(substitutions)
                verdicts.append(entry)
            rows.append(dict(condition=condition, actor=actor, task=task.name, development=verdicts,
                             accepted=read(task / "metrics.json")["success"]))
assert len(rows) == 32
(root / "error-classes.json").write_text(json.dumps(dict(controls=controls, visual_trials=rows), indent=2) + "\n")
for condition in ("full", "generic"):
    group = [r for r in rows if r["condition"] == condition]
    print(condition, "without decoded output", sum(not r["development"] for r in group),
          Counter(v["signal"] for r in group for v in r["development"] if not v["strict"]))
