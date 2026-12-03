"""Calibrate complementary DSP diagnostics on matched speech degradations."""
import argparse
from math import gcd
from pathlib import Path

import numpy as np
from pystoi import stoi
from scipy.io.wavfile import read
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, resample_poly, sosfiltfilt, welch

from media_library.unified_speech_strategy import audio, load, save
from media_library.unified_speech_word_repair import RATE, tokenise

BANDS = ((150, 500), (500, 1000), (1000, 2000), (2000, 3400), (3400, 5100))
FLUTTER_HZ = 1 / .0421
FILTERS = [butter(4, band, btype="bandpass", fs=RATE, output="sos") for band in BANDS]


def decibels(power):
    return 10 * np.log10(np.maximum(power, 1e-10))


def envelope_diagnostics(signal):
    """Power balance and coherent envelope recurrence across five bands."""
    signal = signal / max(np.sqrt(np.mean(signal**2)), 1e-8)
    filtered = np.array([sosfiltfilt(sos, signal) for sos in FILTERS])
    step = round(.004 * RATE)
    energy = uniform_filter1d(filtered**2, size=step, axis=1)[:, ::step]
    wide = np.maximum(energy, 0).sum(axis=0)
    active = wide > .01 * np.quantile(wide, .9)
    if active.sum() < 20:
        raise ValueError("Too little active speech for the DSP diagnostics")

    band_power = decibels(np.mean(filtered**2, axis=1) / np.mean(signal**2))
    # Power relative to each band's speech level prevents one loud band dominating.
    level = np.quantile(energy[:, active], .8, axis=1, keepdims=True)
    usable = (band_power > -38)
    relative = decibels(np.maximum(energy, level * .003) / np.maximum(level, 1e-9))
    # Remove DC via Welch detrending, retain the pauses and keep their original timing.
    coherent = relative[usable].mean(axis=0)
    fs = RATE / step
    frequency, power = welch(coherent, fs=fs, nperseg=min(len(coherent), round(fs)))
    line = abs(frequency - FLUTTER_HZ) <= 1.5
    side = (abs(frequency - FLUTTER_HZ) >= 3) & (abs(frequency - FLUTTER_HZ) <= 8)
    return dict(band_power_db=band_power.tolist(), upper_band_db=float(band_power[-1]),
                flutter_peak_db=float(decibels(np.mean(power[line]) / max(np.mean(power[side]), 1e-10))),
                modulation_hz=FLUTTER_HZ)


def variants(clean):
    time = np.arange(len(clean)) / RATE
    cutoff = butter(6, (300, 3100), btype="bandpass", fs=RATE, output="sos")
    flutter = 1 + .45 * np.sin(2 * np.pi * FLUTTER_HZ * time)
    narrow = sosfiltfilt(cutoff, clean)
    return dict(clean=clean, gain_polarity=-.5*clean, band_limit=narrow,
                flutter=clean*flutter, both=narrow*flutter)


def signed_outliers(baseline, low, high):
    return dict(low_upper_band=baseline["upper_band_db"] < low,
                recurrent_flutter=baseline["flutter_peak_db"] > high)


def read_control(path):
    rate, pcm = read(path)
    if pcm.ndim != 1 or pcm.dtype != np.int16:
        raise ValueError(f"Expected mono signed 16-bit PCM in {path}")
    divisor = gcd(rate, RATE)
    return resample_poly(pcm.astype(np.float64) / 32768, RATE // divisor, rate // divisor)


def controlled(paths, dataset):
    rows = []
    for uid, path in paths:
        clean = read_control(path)
        for name, degraded in variants(clean).items():
            rows.append(dict(dataset=dataset, uid=uid, arm=name,
                             stoi=float(stoi(clean, degraded, RATE)), **envelope_diagnostics(degraded)))
    return rows


def summaries(rows, low, high):
    result = {}
    for dataset in sorted({row["dataset"] for row in rows}):
        result[dataset] = {}
        for arm in sorted({row["arm"] for row in rows if row["dataset"] == dataset}):
            group = [row for row in rows if row["dataset"] == dataset and row["arm"] == arm]
            flags = [signed_outliers(row, low, high) for row in group]
            result[dataset][arm] = dict(cases=len(group),
                 median_upper_band_db=float(np.median([r["upper_band_db"] for r in group])),
                 median_flutter_peak_db=float(np.median([r["flutter_peak_db"] for r in group])),
                 median_stoi=float(np.median([r["stoi"] for r in group])) if "stoi" in group[0] else None,
                 low_upper_band=sum(r["low_upper_band"] for r in flags),
                 recurrent_flutter=sum(r["recurrent_flutter"] for r in flags))
    return result


def run(out, archive, human, recurrence):
    rows = sorted(load(archive / "audio.json"), key=lambda row: row["uid"])
    assert len(rows) == 24 and len({row["uid"] for row in rows}) == 24
    stock = [(r["uid"], r["files"]["say"]) for r in rows]
    held_human = load(human / "native-evaluation.json")
    # A source utterance may contribute several target words to the archive.
    human_paths = sorted({row["path"] for row in held_human})
    human_cases = [(Path(path).stem, path) for path in human_paths]
    calibration = [envelope_diagnostics(audio(path)) for _, path in stock[::2]]
    low = float(np.quantile([r["upper_band_db"] for r in calibration], .05))
    high = float(np.quantile([r["flutter_peak_db"] for r in calibration], .95))
    results = controlled(stock[1::2], "held_stock") + controlled(human_cases, "held_human")
    recurrence_files = {row["uid"]: row["files"] for row in load(recurrence / "audio.json")}
    archived = []
    for row in rows:
        original = recurrence_files[row["uid"]]
        files = {**row["files"], **{arm: original[arm] for arm in ("source-specific", "split-measured")}}
        archived.append(dict(row, files=files))
    focus = []
    for row in archived[1::2]:
        clean = audio(row["files"]["say"])
        for arm, path in row["files"].items():
            wave = audio(path)
            measure = envelope_diagnostics(wave)
            if arm in ("say", "reference-lowpass"):
                measure["stoi"] = float(stoi(clean, wave, RATE))
            results.append(dict(dataset="archived_stock_timeline", uid=row["uid"], arm=arm, **measure))
    for row in archived:
        words = tokenise(row["text"])
        if not {"map", "gate"}.issubset(words):
            continue
        for arm, path in row["files"].items():
            wave = audio(path)
            focus.append(dict(uid=row["uid"], text=row["text"], arm=arm,
                              **envelope_diagnostics(wave)))
    out.mkdir(parents=True, exist_ok=False)
    save(out / "measurements.json", results)
    save(out / "map-gate.json", focus)
    summary = summaries(results, low, high)
    save(out / "scores.json", dict(thresholds=dict(upper_band_db=low, flutter_peak_db=high),
         calibration_uids=[uid for uid, _ in stock[::2]], systems=summary,
         sample_rate=RATE, flutter_hz=FLUTTER_HZ, acoustic_bands_hz=BANDS,
         stoi_scope="Same-duration controlled distortions. No time warp or STOI for synthesized variants.",
         verdict="Per-diagnostic flags only. Quantiles fitted to 12 clean stock sentences. "
                 "Thresholds receive no human or degraded calibration signals."))
    print({group: {arm: (row["low_upper_band"], row["recurrent_flutter"])
                   for arm, row in arms.items()} for group, arms in summary.items()}, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--archive", type=Path, default=Path("artifacts/resonance/highband-release-1"))
    parser.add_argument("--human", type=Path, default=Path("artifacts/resonance/paired-human-data-1"))
    parser.add_argument("--recurrence", type=Path, default=Path("artifacts/resonance/noise-recurrence-2"))
    args = parser.parse_args()
    run(args.out, args.archive, args.human, args.recurrence)
