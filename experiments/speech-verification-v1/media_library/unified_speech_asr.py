"""Check the intelligibility of restored speech with a fixed offline recognizer."""
import argparse
import json
from pathlib import Path
import re

import numpy as np
from scipy.io.wavfile import read
from scipy.signal import resample_poly
import torch
import whisper


def words(text):
    return re.findall("[a-z]+", text.lower())


def distance(source, target):
    prior = list(range(len(target) + 1))
    for position, word in enumerate(source, start=1):
        row = [position]
        for i, other in enumerate(target, start=1):
            row.append(min(row[-1] + 1, prior[i] + 1, prior[i - 1] + (word != other)))
        prior = row
    return prior[-1]


def run(directory, archive, arms=("unified", "specialists")):
    rows = json.loads((directory / "speech-test.json").read_text())
    by_text = {}
    for row in rows:
        by_text.setdefault(row["text"], []).append(row)
    # Fixed before transcription. Balance speaker IDs when multiple renders exist.
    selected = [next((row for row in same_text if row["voice"] == i % 3 + 1), same_text[0])
                for i, same_text in enumerate(by_text.values())]
    (directory / "asr-protocol.json").write_text(json.dumps(dict(
        recognizer="Whisper base.en, CPU, fixed greedy decoding",
        selection="One WAV per distinct held-out transcript; cycle through the three voices when possible",
        ids=[row["id"] for row in selected],
        baseline="Teacher and previous six-thousand-sentence specialist transcripts scored offline with the same recognizer in the original study",
    ), indent=2))
    torch.set_num_threads(3)
    cache = Path.home() / ".cache" / "whisper" / "base.en.pt"
    if not cache.is_file():
        raise FileNotFoundError(cache)
    network = whisper.load_model(str(cache), device="cpu")
    results = {}
    for arm in arms:
        current = []
        for row in selected:
            rate, signal = read(directory / arm / (row["id"] + ".wav"))
            sound = resample_poly(signal.astype(np.float32) / 32768, 16000, rate).astype(np.float32)
            guess = network.transcribe(sound, language="en", fp16=False, temperature=0,
                                       condition_on_previous_text=False, verbose=None)["text"].strip()
            target = words(row["text"])
            current.append(dict(id=row["id"], reference=row["text"], voice=row["voice"], transcript=guess,
                                errors=distance(target, words(guess)), words=len(target)))
        results[arm] = current
        print(arm, len(current), "clips scored", flush=True)
    for arm, filename in (("teacher", "source-results.json"), ("previous_specialist", "weights-results.json")):
        previous = {row["id"]: row for row in json.loads((archive / filename).read_text())}
        results[arm] = [dict(id=row["id"], reference=row["text"], voice=row["voice"],
                             **{k: previous[row["id"]][k] for k in ("transcript", "errors", "words")})
                        for row in selected if row["id"] in previous]
    summary = {}
    for arm, scored in results.items():
        errors, count = (sum(row[key] for row in scored) for key in ("errors", "words"))
        summary[arm] = dict(utterances=len(scored), exact=sum(row["errors"] == 0 for row in scored),
                            errors=errors, words=count, wer=errors / count if count else None)
    (directory / "asr-utterances.json").write_text(json.dumps(results, indent=2))
    (directory / "asr-summary.json").write_text(json.dumps(summary, indent=2))
    print(summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--arms", nargs="+", default=("unified", "specialists"))
    args = parser.parse_args()
    run(args.directory, args.archive, args.arms)
