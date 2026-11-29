"""Compare model conditions using paired audited visual predictions."""
import json
from pathlib import Path

out = Path(__file__).resolve().parent
full = out.parent / "audio-source-distillation-1/weight-transfer"
base = out.parent / "weight-transfer-1/base-audit.json"
def results(path):
    rows = json.loads(path.read_text())["rows"]
    lookup = {(r["context"], r["kind"], r["seed"]): r["passed"] for r in rows}
    assert len(lookup) == len(rows) == 16
    return lookup

report = {}
for actor in ("audio-7101", "audio-7102"):
    conditions = [results(p) for p in (base, full/f"{actor}-audit.json", out/f"{actor}-audit.json")]
    baseline, described, generic = conditions
    assert baseline.keys() == described.keys() == generic.keys()
    by_group = {}
    for context in ("none", "source"):
        for width in ["all", *sorted({key[1] for key in baseline})]:
            keys = [key for key in baseline if key[0]==context and (width=="all" or key[1]==width)]
            by_group[f"{context}/{width}"] = dict(
                n=len(keys), base=sum(baseline[k] for k in keys),
                full=sum(described[k] for k in keys), generic=sum(generic[k] for k in keys),
                full_only=[k[2] for k in keys if described[k] and not generic[k]],
                generic_only=[k[2] for k in keys if generic[k] and not described[k]])
    report[actor] = by_group
(out/"comparison.json").write_text(json.dumps(report,indent=2)+"\n")
