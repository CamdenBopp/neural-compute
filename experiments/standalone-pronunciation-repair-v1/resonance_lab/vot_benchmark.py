"""Audit a positive-VOT detector on hand-annotated AutoVOT tutorial pairs."""
import argparse
from collections import Counter
from pathlib import Path
import re

import numpy as np
from scipy.io.wavfile import read
from scipy.ndimage import uniform_filter1d
from scipy.optimize import minimize
from scipy.signal import butter, sosfiltfilt
from scipy.special import logsumexp

from media_library.unified_speech_strategy import save

FIXTURE_REV = "7901092b870cde2d2e8a985deca9d01baffcecfc"
STOPS = {"voiced": "B", "voiceless": "P"}


def tiers(path):
    """Read the long-text Praat IntervalTiers in the pinned fixture."""
    parts = re.split(r"(?m)^\s+item \[\d+\]:", path.read_text(encoding="utf-8-sig"))[1:]
    number = r"([\d.eE+-]+)"
    interval = rf'xmin = {number}\s+xmax = {number}\s+text = "((?:""|[^"])*)"'
    return {re.search(r'name = "([^"]+)"', part)[1]:
            [(float(a), float(b), word.replace('""', '"')) for a, b, word in re.findall(interval, part)]
            for part in parts}


def band(signal, rate, edges):
    return sosfiltfilt(butter(3, edges, btype="bandpass", fs=rate, output="sos"), signal)


def waveform_features(seconds, signal, rate):
    positions = np.rint(seconds * rate).astype(int)
    result = []
    for low, high in ((100, 600), (600, 1500), (1500, 3000), (3000, 4800)):
        lane = band(signal, rate, (low, high))
        for ms in (3, 12):
            power = uniform_filter1d(lane**2, size=round(rate*ms/1000))
            level = 10*np.log10(np.maximum(power, 1e-10))
            rise = level[positions] - level[np.maximum(0, positions-round(rate*.006))]
            result.extend((level[positions], rise))
    # A forward window supplies evidence of sustained periodic voicing.
    lane = band(signal, rate, (80, 1800))
    width = round(rate*.027)
    padded = np.pad(lane, (0, width))
    frames = np.lib.stride_tricks.sliding_window_view(padded, width)[positions].copy()
    frames -= frames.mean(axis=1, keepdims=True)
    strongest = np.zeros(len(frames))
    for lag in range(round(rate / 400), round(rate / 75)+1, 2):
        first, second = frames[:, :-lag], frames[:, lag:]
        dot = np.sum(first * second, axis=1)
        norm = np.sqrt(np.sum(first**2, axis=1)*np.sum(second**2, axis=1))
        strongest = np.maximum(strongest, dot/np.maximum(norm, 1e-10))
    result.append(strongest)
    return np.column_stack(result)


def load_fixture(root):
    rows = []
    for item in sorted(root.glob("*/*/*.TextGrid")):
        phase, category, _ = item.relative_to(root).parts
        data = tiers(item)
        relevant = [(lo, hi, word) for lo, hi, word in data["words"] if word]
        move = next(i for i, (_, _, word) in enumerate(relevant) if word == "MOVE")
        phone = STOPS[category]
        start, end, word = next(interval for interval in relevant[move+1:] if interval[2].startswith(phone))
        phone_ends = [b for a, b, name in data["phones"] if name == phone and abs(a-start) < .026]
        phone_end = phone_ends[0] if phone_ends else start + .075
        marks = [(lo, hi) for lo, hi, mark in data["vot"] if mark == "vot"]
        if len(marks) != 1:
            raise ValueError(f"Expected one manual event in {item.name}")
        rate, pcm = read(item.with_suffix(".wav"))
        if pcm.dtype != np.int16 or pcm.ndim != 1:
            raise ValueError(f"Expected mono signed 16-bit PCM in {item.name}")
        signal = pcm.astype(np.float64) / 32768
        signal /= max(np.sqrt(np.mean(signal**2)), 1e-7)
        seconds = np.arange(max(0., start-.04), min(end+.02, start+.24, (len(signal)-1)/rate), .001)
        clock = np.column_stack(((seconds-start)*10, (seconds-phone_end)*10,
                                 ((seconds-phone_end)*10)**2, np.full(len(seconds), float(phone=="P"))))
        clean = waveform_features(seconds, signal, rate)
        filtered = sosfiltfilt(butter(6, (300, 3100), btype="bandpass", fs=rate, output="sos"), signal)
        narrow = waveform_features(seconds, filtered, rate)
        rows.append(dict(uid=item.stem, phase=phase, speaker=item.stem.split("_")[1], word=word,
                         phone=phone, word_start=start, phone_end=phone_end, times=seconds, marks=marks[0],
                         alignment=clock, acoustic=np.column_stack((clock,clean)),
                         narrow=np.column_stack((clock,narrow))))
    return rows


def fit_ridge(rows, arm):
    matrix = np.concatenate([row[arm] for row in rows])
    mean = matrix.mean(axis=0)
    scale = matrix.std(axis=0).clip(1e-5)
    design = (matrix-mean)/scale
    labels = np.concatenate([np.exp(-.5*((row["times"][:,None]-row["marks"])/.005)**2) for row in rows])
    weight = .15 + labels.max(axis=1)
    regularization = np.eye(design.shape[1])*10.
    # Center the design with the fit weights to preserve an unpenalized intercept.
    design -= np.average(design, axis=0, weights=weight)
    weighted = design.T * weight
    return mean, scale, np.linalg.solve(weighted @ design + regularization, weighted @ labels)


def fit_event_distribution(rows, arm):
    matrix = np.concatenate([row[arm] for row in rows])
    mean = matrix.mean(axis=0)
    scale = matrix.std(axis=0).clip(1e-5)
    width = max(len(row[arm]) for row in rows)
    size = matrix.shape[1]
    design = np.zeros((len(rows), width, size))
    labels = np.full((len(rows), width, 2), -np.inf)
    for i, row in enumerate(rows):
        length = len(row[arm])
        design[i, :length] = (row[arm]-mean)/scale
        labels[i, :length] = -.5*((row["times"][:,None]-row["marks"])/.005)**2
    targets = np.exp(labels-logsumexp(labels, axis=1, keepdims=True))
    mask = np.isfinite(labels)
    flat = design.reshape(-1,size)
    regularization = .025

    def loss(weights):
        coeff = weights.reshape(size,2)
        local = (flat @ coeff).reshape(labels.shape)
        normalizer = logsumexp(np.where(mask,local,-np.inf),axis=1,keepdims=True)
        predicted = np.exp(np.where(mask,local-normalizer,-np.inf))
        value = (normalizer.sum()-np.sum(targets*local))/len(rows)
        gradient = flat.T @ (predicted-targets).reshape(-1,2)/len(rows)
        return value+.5*regularization*np.sum(coeff**2), (gradient+regularization*coeff).ravel()

    fit_result = minimize(loss,np.zeros(size*2),jac=True,method="L-BFGS-B")
    if not fit_result.success:
        raise RuntimeError(f"VOT fit: {fit_result.message}")
    return mean, scale, fit_result.x.reshape(size,2)


def predict(row, features, checkpoint):
    mean, scale, weights = checkpoint
    design = (row[features]-mean)/scale
    score = design @ weights
    pair_score = score[:,0,None] + score[None,:,1]
    spacing = row["times"][None,:] - row["times"][:,None]
    pair_score[(spacing < 0) | (spacing > .20)] = -np.inf
    indices = np.unravel_index(np.argmax(pair_score), pair_score.shape)
    return row["times"][list(indices)]


def metric(predicted, expected):
    deltas = 1000*(np.asarray(predicted)-np.asarray(expected))
    errors = np.abs(np.column_stack((deltas, deltas[:,1]-deltas[:,0])))
    return {key: dict(mae_ms=float(errors[:,i].mean()), median_ms=float(np.median(errors[:,i])),
                      within_10ms=int((errors[:,i] <= 10).sum()))
            for i, key in enumerate(("release", "voicing", "vot"))}


def run(root, out, scorer):
    rows = load_fixture(root)
    train = [r for r in rows if r["phase"]=="train"]
    test = [r for r in rows if r["phase"]=="test"]
    if len(train) != 150 or len(test) != 58:
        raise ValueError("Unexpected fixture split")
    fit = fit_ridge if scorer == "ridge" else fit_event_distribution
    scores, receipts = {}, []
    for split in ("provided_split", "held_speaker", "held_speaker_and_word",
                  "training_partition_held_speaker", "training_partition_held_speaker_and_word"):
        models = {}
        checks = []
        evaluation = train if split.startswith("training_partition_") else test
        for row in evaluation:
            speaker = row["speaker"] if split != "provided_split" else None
            word = row["word"] if split.endswith("_and_word") else None
            key = (speaker, word)
            if key not in models:
                eligible = [r for r in train if r["speaker"] != speaker and r["word"] != word]
                models[key] = {arm:fit(eligible,arm) for arm in ("alignment","acoustic")}
            candidate = models[key]
            values = {arm:predict(row,arm,candidate[arm]).tolist() for arm in ("alignment","acoustic")}
            values["narrow"] = predict(row,"narrow",candidate["acoustic"]).tolist()
            values["nominal_boundaries"] = [row["word_start"], row["phone_end"]]
            checks.append(dict(uid=row["uid"], speaker=row["speaker"], word=row["word"], phone=row["phone"],
                               expected=row["marks"], predicted=values))
        for cohort in ("B","P","all"):
            subset = [r for r in checks if cohort=="all" or r["phone"]==cohort]
            scores[split+"-"+cohort] = dict(cases=len(subset), **{
                arm:metric([r["predicted"][arm] for r in subset],[r["expected"] for r in subset])
                for arm in ("nominal_boundaries","alignment","acoustic","narrow")})
        receipts.extend(dict(split=split, **row) for row in checks)
    valid = sum(bool(r["times"][0]<=r["marks"][0]<=r["marks"][1]<=r["times"][-1]) for r in test)
    out.mkdir(parents=True, exist_ok=False)
    label_audit = {}
    for split, partition in (("train",train),("test",test)):
        for phone in ("B","P"):
            subset = [r for r in partition if r["phone"] == phone]
            events = np.asarray([r["marks"] for r in subset])
            starts = np.asarray([r["word_start"] for r in subset])
            label_audit[split+"-"+phone] = dict(cases=len(subset),
                median_vot_ms=float(np.median((events[:,1]-events[:,0])*1000)),
                median_release_after_word_start_ms=float(np.median((events[:,0]-starts)*1000)),
                releases_within_1ms_of_word_start=int((abs(events[:,0]-starts) <= .001).sum()),
                endpoints_near_10ms_grid=int((abs(events/.01-np.rint(events/.01)) < .001).sum()),
                endpoints=events.size)
    save(out/"scores.json",dict(tutorial_commit=FIXTURE_REV, scorer=scorer, train=len(train), test=len(test),
                               reference_status=dict(training_partition="Source training targets. Cross-validation uses only other-speaker recordings.",
                                                     provided_test="Source tutorial decoding targets. Annotation provenance differs and is unverified. "
                                                                   "Retained for diagnostics rather than gold scoring."),
                               test_by_speaker=dict(Counter(r["speaker"] for r in test)),
                               annotations_inside_search_window=valid, annotation_audit=label_audit,
                               systems=scores))
    save(out/"measurements.json",receipts)
    for split in ("provided_split-all","held_speaker-all","held_speaker_and_word-all",
                  "training_partition_held_speaker-all","training_partition_held_speaker_and_word-all"):
        print(split,{arm:scores[split][arm]["vot"] for arm in
                     ("nominal_boundaries","alignment","acoustic","narrow")},flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--scorer", choices=("ridge","distribution"), default="distribution")
    args = parser.parse_args()
    run(args.fixtures,args.out,args.scorer)
