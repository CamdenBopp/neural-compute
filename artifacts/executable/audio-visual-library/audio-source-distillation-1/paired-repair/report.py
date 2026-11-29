from pathlib import Path
from collections import Counter
import json
import audit_results

out=Path(__file__).resolve().parent
rows=audit_results.run()
cases={(r["actor"],r["modality"],r["seed"]) for r in rows}
assert len(cases)==12
outcomes={}
for arm in ("generic","trace"):
    outcomes[arm]={(r["actor"],r["modality"],r["seed"]) for r in rows if r["arm"]==arm and r["accepted"]}
lines=["# Can a measured signal discrepancy help the model repair its own controller?","",
       "Both arms saw the same failed program, checkpoint, development message, original request and ordinary verifier error. The trace arm also received the location, expected signal and measured signal of the first differing segment. Each generated one greedy repair. Two previously failed visual proposals had no failed development recording and were excluded before repair.","",
       "| Training seed | Eligible parents | Ordinary error | Error plus location and measurement |",
       "|---|---:|---:|---:|"]
for actor in ("audio-7101","audio-7102"):
    lines.append(f"| {actor} | {sum(k[0]==actor for k in cases)} | {sum(k[0]==actor for k in outcomes['generic'])} | {sum(k[0]==actor for k in outcomes['trace'])} |")
a,b=outcomes.values()
lines+=["",f"Of {len(cases)} paired parents, {len(a&b)} were repaired in both arms, {len(a-b)} only with the ordinary error, {len(b-a)} only with the added trace, and {len(cases-(a|b))} in neither. The parents span {len({(m,s) for _,m,s in cases})} distinct modality/codebook pairs. The same codebook can recur across training seeds.","",
        "| Five fresh messages per parent | Fewer segment edits | Equal | More | Distance unavailable on at least one message |",
        "|---|---:|---:|---:|---:|"]
for arm in ("generic","trace"):
    counts=Counter(r["change"] for r in rows if r["arm"]==arm)
    lines.append(f"| {arm} | {counts['improved']} | {counts['unchanged']} | {counts['worsened']} | {counts['incomplete distance']} |")
lines+=["","Distances compare a repair with its own parent on the same five new messages. Incomplete observations remain in the denominator. A strict pass requires the whole original development and sealed cohort. All generated repairs have recorded prompts and sampled tokens. The ordinary feedback can already contain numerical measurements. Neither arm measures the benefit over another attempt without feedback.","","[Every strict result, token count and distance comparison](audited-comparison.json) · [All per-message changes](fresh-distance-comparison.json) · [Controlled audio waveform replay](audio-boundary-replay/RESULTS.md) · [Protocol](PROTOCOL.md)"]
(out/"RESULTS.md").write_text("\n".join(lines)+"\n")
print("\n".join(lines[6:16]))
