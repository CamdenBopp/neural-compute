import json
import hashlib
from pathlib import Path
from collections import Counter
out=Path(__file__).resolve().parent
rows=json.loads((out/"results.json").read_text())
assert len({(r["group"],r["arm"],r["offset"]) for r in rows})==len(rows)==36
lines=["# Independent transcription of the synthesized words","","Whisper base.en transcribed twelve intended words per row (three four-word sequences). Lower edit counts are better; insertions can push the count above twelve. The order-10 and order-18 stop experiments share the same teacher audio. For whole-donor controls, the intended sequence is the desired composite, and the own-word sequence is the sequence of donors actually synthesized.","","| Word set | Input | Target word edits / 12 | Own-word edits / 12 | Exact target sequences / 3 |","|---|---|---:|---:|---:|"]
for group in ("fricatives","stops10","stops18"):
    for arm in ("teacher","mix","src","end"):
        subset=[r for r in rows if r["group"]==group and r["arm"]==arm]
        assert len(subset)==3
        for r in subset:
            assert r==json.loads((out/group/str(r["offset"])/arm/"transcript.json").read_text())
        lines.append(f"| {group} | {arm} | {sum(r['errors'] for r in subset)} | {sum(r['own_errors'] for r in subset)} | {sum(r['errors']==0 for r in subset)} |")
lines+=["","The recognizer received joined audio with silence between words, without target text or candidate labels. The numbers depend on this recognizer and the prespecified spelling equivalences. Several inputs elicited repeated words or letters. Acoustic template matches should therefore be reported separately from open-vocabulary transcription and human listening.","","[Frozen scoring rules](PROTOCOL.md) · [All transcripts and expected words](results.json) · [Example synthesized sequence](fricatives/1/mix/input.wav) · [Matching DECtalk sequence](fricatives/1/teacher/input.wav)"]
(out/"RESULTS.md").write_text("\n".join(lines)+"\n")
print("\n".join(lines[6:18]))
