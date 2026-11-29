from pathlib import Path
import json
out=Path(__file__).resolve().parent
rows=json.loads((out/"results.json").read_text())
assert len(rows)==9
summary=[]
for row in rows:
    entry={k:row[k] for k in ("seed","parent","condition")}
    for split,n in (("development",2),("fresh",6)):
        checks=row[split]
        assert row["compiled"] and len(checks)==n and all(c["edits"] is not None for c in checks)
        entry[split]=dict(edits=sum(c["edits"] for c in checks),passes=sum(c["passed"] for c in checks),
                          expected=sum(c["segments"] for c in checks))
    summary.append(entry)
lines=["# Timing feedback can help or harm a repair","",
       "We compared all six model-written corrections with the three original programs on the same messages. Two parents share one codebook. Lower edit counts mean fewer changes to signal identity, segment duration or sequence length are needed to recover the requested signal. The two development messages and six fresh messages differ in length, so compare within each column.","",
       "| Parent request | Candidate | Development edits | Fresh edits | Fresh messages passing |","|---|---|---:|---:|---:|"]
for r in summary:
    lines.append(f"| {r['parent']} {r['seed']} | {r['condition']} | {r['development']['edits']} | {r['fresh']['edits']} | {r['fresh']['passes']}/6 |")
lines+=["","All three generic repair prompts left the measured error counts unchanged. With feedback showing the four emitted singleton words, one repair removed all errors, one left the counts unchanged, and one made errors worse. The direction on the development messages agreed with the fresh messages in all six comparisons. Whole-message accuracy hid the regression from 58 to 142 segment edits: both programs passed zero fresh messages. No failed repair reduced errors in this cohort. These examples support tracking partial progress and regressions; they do not show that optimizing segment distance produces better repairs.",
        "","A separate implementation check reproduced 104 prior audio edit counts and obtained identical distances for 114 paired PCM/framebuffer executions, including four pairs with errors. Strict verification also checks execution and the completion marker. [All outcomes](results.json) · [Metric audit](metric-audit.json) · [Prospective replay protocol](PROTOCOL.md)"]
(out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
(out/"RESULTS.md").write_text("\n".join(lines)+"\n")
