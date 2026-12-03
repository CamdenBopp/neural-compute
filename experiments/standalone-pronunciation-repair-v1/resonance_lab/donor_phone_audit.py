"""Audit spoken donor segments with open phoneme decoding and a reciprocal CTC contrast."""
import argparse
from pathlib import Path
import re
from subprocess import run

import numpy as np
from scipy.signal import resample_poly

from media_library.unified_speech_connected_words import samples
from media_library.unified_speech_strategy import audio, load, save


def pronunciations(words, codebook):
    command = ["espeak-ng", "-q", "-v", "en-us", "--ipa=1", "--sep=|", "--stdin"]
    result = run(command, input="".join(f"{w}.\n" for w in words), text=True, capture_output=True, check=True)
    lines = result.stdout.splitlines()
    if len(lines) != len(words):
        raise ValueError("IPA output did not contain one line per word")
    phones = {}
    for word, line in zip(words, lines, strict=True):
        pronunciation = [p for p in re.sub("[ˈˌ]", "", line).replace(" ", "|").split("|") if p]
        if not pronunciation or any(p not in codebook for p in pronunciation):
            raise ValueError(f"Unknown CTC token for {word} / {pronunciation}")
        phones[word] = pronunciation
    return phones


def distance(left, right):
    previous = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        current = [i]
        for j, b in enumerate(right, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def records(plan, recorded, stock, boundaries):
    donors = []
    units = samples(recorded / "connected-word-bank")
    for pair_index, pair in enumerate(load(plan)["pairs"]):
        for role, other in (("target", "control"), ("control", "target")):
            word = pair[role]
            for voice in load(plan)["voices"]:
                if (voice, word) not in units:
                    continue
                donors.append((dict(group=role, pair=pair_index, voice=voice, word=word,
                                    alternate=pair[other]), units[voice, word].astype(np.float32) / 32768))

    anchors = {r["uid"]: r for r in load(stock / "audio.json")}
    spans = {r["uid"]: r["stock_intervals"][-1] for r in load(boundaries / "boundaries.json")}
    for uid, row in anchors.items():
        pair, voice, initial = uid.split("-")
        other = f"{pair}-{voice}-{'b' if initial == 'p' else 'p'}"
        start, stop = spans[uid]
        donors.append((dict(group="stock-control", pair=int(pair), voice=int(voice), word=row["word"],
                            alternate=anchors[other]["word"]), audio(row["files"]["stock"])[start:stop]))
    return donors


def stress_cases(rows):
    stock = [(metadata, wave) for metadata, wave in rows if metadata["group"] == "stock-control"]
    tested = list(stock)
    for metadata, wave in stock:
        other_metadata, other = next(
            (candidate, clip) for candidate, clip in stock
            if candidate["voice"] == metadata["voice"] and candidate["pair"] != metadata["pair"]
        )
        tested.extend((
            (dict(metadata, group="reversed"), wave[::-1]),
            (dict(metadata, group="silence"), np.zeros_like(wave)),
            (dict(metadata, group="unrelated", actual=other_metadata["word"]), other),
        ))
    return tested


def score(rows):
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2ForCTC
    from .phone_contrast_score import scores
    from .phone_feedback_score import MODEL, REVISION

    torch.set_num_threads(3)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    extractor = Wav2Vec2FeatureExtractor.from_pretrained(MODEL, revision=REVISION, local_files_only=True)
    model = Wav2Vec2ForCTC.from_pretrained(MODEL, revision=REVISION, local_files_only=True).eval().to(device)
    vocabulary = load(Path(hf_hub_download(MODEL, "vocab.json", revision=REVISION, local_files_only=True)))
    blank = model.config.pad_token_id
    reverse = {index: phone for phone, index in vocabulary.items()}
    expected = pronunciations(sorted({row[key] for row, _ in rows for key in ("word", "alternate")}), vocabulary)
    receipts = []
    silence = np.zeros(round(.06 * 16000), dtype=np.float32)
    with torch.inference_mode():
        for first in range(0, len(rows), 8):
            portion = rows[first:first + 8]
            waves = [
                np.r_[silence, resample_poly(raw.astype(np.float32), 640, 441), silence]
                for _, raw in portion
            ]
            batch = extractor(waves, sampling_rate=16000, return_tensors="pt", padding=True,
                              return_attention_mask=True)
            try:
                logits = model(**{key: value.to(device) for key, value in batch.items()}).logits.cpu()
            except RuntimeError:
                if device == "cpu":
                    raise
                device = "cpu"
                model.to(device)
                logits = model(**batch).logits.cpu()
            lengths = model._get_feat_extract_output_lengths(batch["attention_mask"].sum(-1)).tolist()
            log_probs = logits.log_softmax(-1)
            for (row, _), emissions, length in zip(portion, log_probs, lengths, strict=True):
                target = expected[row["word"]]
                competitor = expected[row["alternate"]]
                hypotheses = [[vocabulary[p] for p in seq] for seq in (target, competitor)]
                intended, wrong = scores(emissions, length, hypotheses, blank)
                greedy = torch.unique_consecutive(emissions[:length].argmax(-1)).tolist()
                recognized = [reverse[token] for token in greedy if token != blank]
                margin = float(intended - wrong)
                edits = distance(target, recognized)
                receipts.append(dict(row, intended=target, competitor=competitor, open=recognized,
                                     edits=edits, margin=margin, passes=margin > 0 and edits <= 1))
            if first % 80 == 0:
                print(min(first + 8, len(rows)), "/", len(rows), "phone clips scored", flush=True)
    return receipts, dict(model=MODEL, revision=REVISION)


def summarize(rows):
    report = {}
    for group in dict.fromkeys(r["group"] for r in rows):
        subset = [r for r in rows if r["group"] == group]
        report[group] = dict(
            cases=len(subset), forced_correct=sum(r["margin"] > 0 for r in subset),
            open_exact=sum(r["edits"] == 0 for r in subset),
            open_within_one=sum(r["edits"] <= 1 for r in subset),
            forced_and_within_two=sum(r["margin"] > 0 and r["edits"] <= 2 for r in subset),
            pass_both=sum(r["passes"] for r in subset),
            unit_edits=sum(r["edits"] for r in subset),
            expected_units=sum(len(r["intended"]) for r in subset),
        )
    grouped = {}
    for row in rows:
        if row["group"] not in ("target", "control"):
            continue
        grouped.setdefault((row["pair"], row["voice"]), {})[row["group"]] = row
    pairs = [
        dict(pair=pair, voice=voice, target=arms["target"]["word"], control=arms["control"]["word"])
        for (pair, voice), arms in sorted(grouped.items())
        if len(arms) == 2 and all(r["passes"] for r in arms.values())
    ]
    return report, pairs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "recorded", "stock", "boundaries", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--stress-controls", action="store_true")
    args = parser.parse_args()
    generated = records(args.plan, args.recorded, args.stock, args.boundaries)
    receipts, model = score(stress_cases(generated) if args.stress_controls else generated)
    stats, pairs = summarize(receipts)
    args.out.mkdir(parents=True, exist_ok=False)
    save(args.out / "per-clip.json", receipts)
    save(args.out / "paired-cells.json", pairs)
    save(args.out / "scores.json", dict(
        **model, report=stats, retained_pairs=len(pairs),
        criterion="Intended CTC label sequence beats the paired alternative and the open phonetic "
                  "decode differs by at most one unit. Calibration uses held stock words without tuning.",
    ))
    print(stats, "matched cells retained", len(pairs), flush=True)
