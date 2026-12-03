"""Score controlled speech renders with paired transcript and position audits."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

import numpy as np
from scipy.io.wavfile import read
from scipy.signal import resample_poly
import torch
import torchaudio


def tokens(text):
    return re.findall("[a-z]+", text.lower())


def edits(reference, hypothesis):
    m, n = len(reference), len(hypothesis)
    d = np.zeros((m + 1, n + 1), dtype=int)
    d[:, 0], d[0, :] = np.arange(m + 1), np.arange(n + 1)
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            d[i, j] = min(d[i-1, j] + 1, d[i, j-1] + 1,
                          d[i-1, j-1] + int(reference[i-1] != hypothesis[j-1]))
    substitutions, deletions, insertions = [], [], []
    i, j = m, n
    while i or j:
        if i and j and d[i,j] == d[i-1,j-1] + int(reference[i-1] != hypothesis[j-1]):
            if reference[i-1] != hypothesis[j-1]:
                substitutions.append((i-1, reference[i-1], hypothesis[j-1]))
            i, j = i-1, j-1
        elif i and d[i,j] == d[i-1,j] + 1:
            deletions.append((i-1, reference[i-1]))
            i -= 1
        else:
            insertions.append((i, hypothesis[j-1]))
            j -= 1
    return dict(errors=int(d[m,n]), words=m, substitutions=substitutions, deletions=deletions, insertions=insertions)


def summarize(results):
    out = {}
    for name, group in results.items():
        arms = {}
        for arm in sorted({r["arm"] for r in group}):
            rows = [r for r in group if r["arm"] == arm]
            counts = Counter()
            substitutions, deletions = Counter(), Counter()
            for row in rows:
                counts["errors"] += row["errors"]
                counts["words"] += row["words"]
                counts["exact"] += row["errors"] == 0
                for kind in ("substitutions", "deletions", "insertions"):
                    counts[kind] += len(row[kind])
                for pos, token, substituted in row["substitutions"]:
                    counts[f"position_{pos+1}"] += 1
                    substitutions[f"{token} → {substituted}"] += 1
                for pos, token in row["deletions"]:
                    counts[f"position_{pos+1}"] += 1
                    deletions[token] += 1
            arms[arm] = dict(**counts, wer=counts["errors"]/counts["words"], clips=len(rows),
                             frequent_substitutions=substitutions.most_common(8),
                             frequent_deletions=deletions.most_common(8))
        out[name] = arms
    return out


def read_audio(file):
    rate, wav = read(file)
    return torch.from_numpy(resample_poly(wav.astype(np.float32) / 32768, 16000, rate))


def recognize_ctc(rows, *, batch_exact_lengths=False, target_region=False):
    torch.set_num_threads(3)
    bundle = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    network = bundle.get_model().eval().to(device)
    labels = bundle.get_labels()
    if target_region:
        hop, receptive = 1, 1
        for layer in network.feature_extractor.conv_layers:
            receptive += (layer.kernel_size-1)*hop
            hop *= layer.stride
    buckets = defaultdict(list)
    for row in rows:
        for arm, filename in row["files"].items():
            wave = read_audio(filename)
            bucket = len(wave) if batch_exact_lengths else (len(wave) + 319) // 320
            buckets[bucket].append((row, arm, wave))
    total = sum(len(bucket) for bucket in buckets.values())
    result = []
    with torch.inference_mode():
        for _, candidates in sorted(buckets.items()):
            for start in range(0, len(candidates), 10):
                part = candidates[start:start+10]
                length = torch.tensor([len(wave) for _, _, wave in part])
                # Group normalization in the feature encoder is sensitive to excessive padding.
                audio = torch.zeros(len(part), int(length.max()))
                for i, (_, _, wave) in enumerate(part):
                    audio[i, :len(wave)] = wave
                try:
                    output, sizes = network(audio.to(device), length.to(device))
                except RuntimeError:
                    if device == "cpu":
                        raise
                    device = "cpu"
                    network.to("cpu")
                    output, sizes = network(audio, length)
                for (row, arm, _), path, length in zip(part, output.argmax(-1).cpu(), sizes.cpu()):
                    if target_region:
                        unique, widths = torch.unique_consecutive(path[:int(length)], return_counts=True)
                    else:
                        unique = torch.unique_consecutive(path[:int(length)])
                    raw = unique.tolist()
                    guess = "".join(labels[k] for k in raw if k).replace("|", " ").lower().strip()
                    result.append(dict(uid=row["uid"], group=row.get("group"), voice=row["voice"], arm=arm,
                                       text=row["text"], transcript=guess, **edits(tokens(row["text"]), tokens(guess))))
                    if target_region:
                        start = row["target_start_seconds"]*16000
                        stop = row["target_end_seconds"]*16000
                        cursor = 0
                        in_region = []
                        for token, width in zip(raw,widths.tolist(),strict=True):
                            center = (cursor + (width-1)/2)*hop + (receptive-1)/2
                            if token and start <= center < stop:
                                in_region.append(labels[token])
                            cursor += width
                        result[-1]["target_transcript"] = "".join(in_region).replace("|", " ").lower().strip()
                if len(result) // 120 > (len(result) - len(part)) // 120:
                    print(len(result), "/", total, "clips scored", flush=True)
    return result


def recognize_whisper(rows, arms=None, eligible=None, prompts=("0300", "0302", "0305")):
    import whisper

    torch.set_num_threads(3)
    cached = Path.home()/".cache/whisper/base.en.pt"
    network = whisper.load_model(str(cached), device="cpu")
    result = []
    if arms is None:
        if "restore-low-band" in rows[0]["files"]:
            arms = ("restore-high-band", "restore-low-band")
        else:
            arms = ("say-direct", "oracle-word", "teacher-spectrum", "teacher-timing", "model")
    if eligible is None:
        eligible = ("Ava (Premium)", "Alex", "Daniel (English (UK))", "Nathan (Enhanced)",
                    "Rachel", "Samantha (English (US))")
    subset = [r for r in rows if r["voice"] in eligible and r["id"] in prompts]
    for row in subset:
        for arm in arms:
            wav = read_audio(row["files"][arm]).numpy()
            guess = network.transcribe(wav, language="en", fp16=False, temperature=0,
                                       condition_on_previous_text=False, verbose=None)["text"].strip()
            result.append(dict(uid=row["uid"], group=row.get("group"), voice=row["voice"], arm=arm, text=row["text"],
                               transcript=guess, **edits(tokens(row["text"]), tokens(guess))))
        if len(result) % 15 == 0:
            print(len(result), "/", len(subset)*len(arms), "Whisper clips scored", flush=True)
    return result


def run(directory, use_whisper):
    manifest = json.loads((directory / "audio.json").read_text())
    result = (recognize_whisper if use_whisper else recognize_ctc)(manifest)
    suites = {"all": result}
    for group in sorted({row["group"] for row in result if row["group"]}):
        suites[group] = [row for row in result if row["group"] == group]
    tag = "whisper" if use_whisper else "ctc"
    (directory / f"{tag}-utterances.json").write_text(json.dumps(result, indent=2))
    summary = summarize(suites)
    (directory / f"{tag}-summary.json").write_text(json.dumps(summary, indent=2))
    print({group: {key: round(value["wer"]*100,1) for key,value in arms.items()}
           for group,arms in summary.items()}, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--whisper", action="store_true")
    args = cli.parse_args()
    run(args.directory, args.whisper)
