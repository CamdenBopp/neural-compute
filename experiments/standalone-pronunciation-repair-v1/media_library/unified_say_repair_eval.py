"""Reserve new prompts and score acoustic-head comparisons."""
import argparse
import json
from pathlib import Path
import re

CONVERSATIONAL = (
    "Ava (Premium)", "Alex", "Daniel (English (UK))", "Nathan (Enhanced)",
    "Rachel", "Samantha (English (US))", "Tessa", "Zoe (Premium)",
)
HELDOUT = (
    "Will you keep that book near the tree?",
    "Can she put the green key with the map?",
    "We can hear the voice though she will turn near the wall.",
    "Did he move the red chair near the gate?",
    "They will pack the cup then walk to the shop.",
    "Read the name then turn near the yard.",
)


def load(file):
    return json.loads(file.read_text())


def prepare(root, checkpoint, bank):
    from concurrent.futures import ThreadPoolExecutor
    import tempfile

    import numpy as np
    from scipy.io.wavfile import write
    from scipy.signal import resample_poly

    from .unified_say_collect import RATE, speak, trim

    def words(text):
        return tuple(re.findall("[a-z]+", text.lower()))

    prior = set()
    for file in (bank / "prompts.json", Path("artifacts/source_filter/six-thousand/manifest.json"),
                 Path("artifacts/unified-model/standalone-teacher-data/teacher-training.json")):
        prior.update(words(row["text"]) for row in load(file) if row.get("split") != "test")
    vocabulary = set(load(checkpoint / "vocabulary.json"))
    assert all(set(words(p)) <= vocabulary and words(p) not in prior for p in HELDOUT)
    choices = [(index, item["name"], i, p) for index, item in enumerate(load(checkpoint / "voices.json"))
               if item["name"] in CONVERSATIONAL for i, p in enumerate(HELDOUT)]
    teachers = root / "teachers"
    teachers.mkdir(parents=True, exist_ok=True)

    def render(case):
        speaker, voice, i, text = case
        uid = f"{speaker:03d}-new-{i+1}"
        dest = teachers / (uid+".wav")
        with tempfile.TemporaryDirectory() as scratch:
            pcm = speak(voice,[dict(text=text)],Path(scratch))[0]
        signal = resample_poly(trim(pcm),1,2) / 32768
        signal *= min(.085/max(np.std(signal),1e-8),.95/max(abs(signal)))
        write(dest, RATE, np.rint(signal * 32767).astype("<i2"))
        return dict(uid=uid, voice=voice, voice_index=speaker, id=f"new-{i+1}", text=text,
                    files={"say": str(dest)})

    with ThreadPoolExecutor(max_workers=12) as pool:
        records = list(pool.map(render, choices))
    (root/"reference.json").write_text(json.dumps(records,indent=2))
    print(len(records),"reserved voice/prompt pairs",flush=True)


def score(root, recognizer):
    from .unified_say_diagnostic_asr import recognize_ctc, recognize_whisper, summarize

    rows = load(root / "audio.json")
    if recognizer == "whisper":
        # Matched alternating prompts, covering every voice and every candidate.
        rows = [r for r in rows if r["id"] in ("new-1","new-3","new-5")]
        summary = recognize_whisper(rows, arms=tuple(rows[0]["files"]), eligible=CONVERSATIONAL,
                                    prompts=("new-1","new-3","new-5"))
    else:
        summary = recognize_ctc(rows)
    counts = summarize({"all": summary})
    (root/f"{recognizer}-utterances.json").write_text(json.dumps(summary,indent=2))
    (root/f"{recognizer}-summary.json").write_text(json.dumps(counts,indent=2))
    print({name:dict(errors=stat["errors"],words=stat["words"],wer=round(100*stat["wer"],2))
           for name,stat in counts["all"].items()},flush=True)


def score_ceiling(root):
    from .unified_say_diagnostic_asr import recognize_whisper, summarize

    rows = load(root / "audio.json")
    prior = load(root.parent / "whisper-utterances.json")
    uids = {row["uid"] for row in rows} & {row["uid"] for row in prior}
    result = recognize_whisper([row for row in rows if row["uid"] in uids],
                               arms=("knots-8", "knots-16", "knots-24"))
    anchors = ("teacher-timing", "oracle-word", "say-direct")
    result.extend(row for row in prior if row["uid"] in uids and row["arm"] in anchors)
    (root / "whisper-utterances.json").write_text(json.dumps(result, indent=2))
    (root / "whisper-summary.json").write_text(json.dumps(summarize({"paired": result}), indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("root",type=Path)
    prep.add_argument("checkpoint",type=Path)
    prep.add_argument("bank",type=Path)
    audit = commands.add_parser("score")
    audit.add_argument("root",type=Path)
    audit.add_argument("recognizer",choices=("ctc","whisper"))
    ceiling = commands.add_parser("score-ceiling")
    ceiling.add_argument("root", type=Path)
    args=cli.parse_args()
    if args.action=="prepare":
        prepare(args.root,args.checkpoint,args.bank)
    elif args.action=="score":
        score(args.root,args.recognizer)
    else:
        score_ceiling(args.root)
