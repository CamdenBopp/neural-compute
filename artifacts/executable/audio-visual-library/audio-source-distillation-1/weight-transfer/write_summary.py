"""Report the registered visual comparison after both final adapters pass replay."""
from pathlib import Path
import json

out=Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_text())
paired=read(out/"paired-visual.json")
lines=["# Does training on verified audio code help on the reserved visual tasks?","",
       "Six source-assisted audio controllers supplied the supervised training targets. All used four-bit codewords. Two final adapters were evaluated on the same eight new visual specifications, once with the codebook request alone and once with an earlier verified audio controller visible. Each accepted proposal passed two development and four sealed messages.","",
       "| Visual condition | Base | Audio seed 7101 | Audio seed 7102 |","|---|---:|---:|---:|"]
for context,name in (("none","No source"),("source","Source visible")):
    for group,desc in (("all","all widths"),("neutral-four","four bits"),("neutral-variable","variable width")):
        a,b=[paired[f"audio-{seed}"][f"{context}/{group}"] for seed in (7101,7102)]
        assert a["base_passes"]==b["base_passes"] and a["tasks"]==b["tasks"]
        lines.append(f'| {name}, {desc} | {a["base_passes"]}/{a["tasks"]} | {a["adapted_passes"]}/{a["tasks"]} | {b["adapted_passes"]}/{b["tasks"]} |')
lines.extend(["","| Paired changes from base | Gained tasks | Lost tasks |","|---|---|---|"])
for actor in paired:
    for context in ("none","source"):
        v=paired[actor][f"{context}/all"]
        def seeds(k):
            return ", ".join(map(str,v[k])) or "None"
        lines.append(f'| {actor}, {context} | {seeds("new_wins")} | {seeds("lost_wins")} |')
lines.extend(["","Without a source, both seeds gained the same fixed-width task and lost the same fixed-width task. Neither solved a variable-width task. The eight paired requests were reused across seeds, so these are eight distinct tasks. The model never saw PCM during supervised training. Its targets were controller source code.",
              "","On both seeds, a diagnostic copy with corrected gap arguments passed all six evaluation messages for three of four variable-width tasks, plus two fresh state-covering messages each. This isolates an error in the generated programs. Human-supplied corrections were excluded from the scores.",
              "","[Paired outcomes](paired-visual.json) · [Seed 7101 audit](audio-7101-audit.json) · [Seed 7102 audit](audio-7102-audit.json) · [Independent width-curriculum test](../../width-curriculum-1/PROTOCOL.md)"])
(out/"RESULTS.md").write_text("\n".join(lines)+"\n")
