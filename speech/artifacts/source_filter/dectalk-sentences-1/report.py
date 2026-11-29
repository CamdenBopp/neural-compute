from pathlib import Path
import json
import wave
from statistics import mean

out=Path(__file__).resolve().parent
load=lambda name:json.loads((out/name).read_text())
rows=load("manifest.json")
scores=load("metrics.json")
recognition=load("recognition.json")
held={i for i,row in enumerate(rows) if row["split"]=="test"}
long={i for i in held if len(rows[i]["text"].split())>=24}
assert len(held)==16 and len(long)==8
lines=["# Training on continuous DECtalk sentences","",
       "The 250-word checkpoint supplied the acoustic weights. A new context layer used the preceding and following word, sentence position and punctuation. Training aligned isolated-word spectral templates to continuous recordings to estimate word boundaries. At inference the model predicted each word’s duration and spectrum from text and synthesized the sentence in one pass through the waveform renderer.",
       "", "DECtalk read 96 training sentences and 16 reserved sentences. All words were in the original vocabulary. The sentences use a small set of phrase templates. The longer items combine clauses from within their split, so the eight longer test items share wording with the eight shorter test items. The measurements describe recombinations of familiar words and phrases.",
       "", "| Test set | Speech source | Word edits / reference words | Word error rate | Mean absolute duration error |",
       "|---|---|---:|---:|---:|"]
for label,indices in (("All 16",held),("Eight long sentences",long)):
    for arm in ("teacher","word-baseline","sentence-trained"):
        group=[r for r in recognition if r["arm"]==arm and r["index"] in indices]
        assert len(group)==len(indices)
        errors=sum(r["errors"] for r in group)
        denom=sum(r["words"] for r in group)
        duration="—" if arm=="teacher" else f'{mean(r["duration_error_seconds"] for r in scores if r["arm"]==arm and r["index"] in indices):.2f} s'
        lines.append(f"| {label} | {arm} | {errors}/{denom} | {100*errors/denom:.1f}% | {duration} |")
lines+=["","Word error rate uses unprompted Whisper base.en and counts insertions, deletions and substitutions. Duration is compared with the trimmed teacher recording. The sentence-trained and baseline results differ in acoustic training, duration prediction and waveform assembly, so changes cannot be attributed to any one of these.",
        "","[Sentence-trained example](sentence-trained/104.wav) · [Word-model baseline](word-baseline/104.wav) · [DECtalk reference](teacher/104.wav) · [Transcripts](recognition.json) · [Texts and splits](manifest.json)"]
(out/"RESULTS.md").write_text("\n".join(lines)+"\n")
print("\n".join(lines[-10:]))
