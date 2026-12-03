"""Test word-final /k/ shape with energy-matched edits on a frozen renderer."""
import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read, write
from scipy.signal import butter, sosfiltfilt

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE
from .word_duration_ablation import grade

BASE = "renderer_stock_duration"
STOCK = "generated_stock_50"
TAIL_MS = 90
CENTER_MS = 28
FADE_MS = 6
SEED = 84219
ARMS = (BASE, "spread", "burst", "closure", "closure_burst", "stock_tail", STOCK)
SPECTRAL_FILTER = butter(4, (2200, 4900), btype="bandpass", fs=RATE, output="sos")


def pcm(file):
    rate, wave = read(file)
    if rate != RATE or wave.dtype != np.int16 or wave.ndim != 1:
        raise ValueError(f"Unsupported PCM in {file}")
    return wave


def extent(ms):
    return round(ms * RATE / 1000)


def shape_edits(target, stock, seed):
    length = extent(TAIL_MS)
    time = np.arange(length) / RATE * 1000
    center = TAIL_MS - CENTER_MS
    taper = np.ones(length)
    fade = extent(FADE_MS)
    ramp = .5 - .5 * np.cos(np.linspace(0, np.pi, fade))
    taper[:fade] = ramp
    taper[-fade:] = ramp[::-1]
    high = sosfiltfilt(SPECTRAL_FILTER, target)[-length:]
    low = target[-length:] - high
    window = slice(fade, length - fade)
    reference_energy = np.sum(high[window]**2)
    noise = np.random.default_rng(seed).standard_normal(length + 256)
    noise = sosfiltfilt(SPECTRAL_FILTER, noise)[128:-128]

    def replace(envelope):
        wave = noise * envelope
        # Match the energy including the fixed transition between original and replacement band.
        original = high * (1 - taper)
        added = wave * taper
        original_energy = np.sum(original[window]**2)
        cross = np.dot(original[window], added[window])
        added_energy = np.dot(added[window], added[window])
        scale = (-cross + np.sqrt(cross**2 + added_energy * (reference_energy - original_energy))) / added_energy
        return original + scale * added

    burst = replace(np.exp(-.5 * ((time - center) / 2.8)**2))
    spread = replace(np.exp(-.5 * ((time - center) / 16.)**2))
    # Smooth attenuation of the low-band sound during the interval preceding the burst.
    close_on = .5 - .5 * np.cos(np.pi * np.clip((time - (center - 29)) / 5, 0, 1))
    close_off = .5 - .5 * np.cos(np.pi * np.clip((time - (center - 5)) / 5, 0, 1))
    gate = 1 - .85 * close_on * (1 - close_off)
    options = dict(
        spread=low + spread, burst=low + burst, closure=low * gate + high,
        closure_burst=low * gate + burst,
        stock_tail=target[-length:] * (1 - taper) + stock[-length:] * taper,
    )
    energies = dict(original=float(reference_energy), spread=float(np.sum(spread[window]**2)),
                    burst=float(np.sum(burst[window]**2)))
    return options, energies


def render(oracle, out):
    rows = load(oracle / "audio.json")
    edges = {r["uid"]: r for r in load(oracle / "edges.json")}
    out.mkdir(parents=True, exist_ok=False)
    examples, receipts = [], []
    for index, row in enumerate(rows):
        uid = row["uid"]
        info = edges[uid]
        if info["phones"][-1] != "k":
            continue
        base, stock = (pcm(row["files"][arm]) for arm in (BASE, STOCK))
        duration = info["fixed_target_samples"]
        options, energies = shape_edits(base[-duration:] / 32768, stock[-duration:] / 32768, SEED + index)
        if not all(np.isclose(v, energies["original"], rtol=1e-7) for v in energies.values()):
            raise ValueError(f"High-band comparison energy mismatch for {uid}")
        paths = {arm: row["files"][arm] for arm in (BASE, STOCK)}
        limit = len(base) - extent(TAIL_MS)
        for arm, ending in options.items():
            if np.max(abs(ending)) >= .999:
                raise ValueError(f"Final stop edit clipped in {uid} / {arm}")
            destination = out / f"{uid}-{arm}.wav"
            write(destination, RATE, np.r_[base[:limit], np.rint(ending * 32768).astype(np.int16)])
            paths[arm] = str(destination)
        examples.append(dict(row, files={arm: paths[arm] for arm in ARMS}))
        receipts.append(dict(
            uid=uid, word=row["word"], unchanged_samples=limit, replaced_samples=extent(TAIL_MS),
            high_band_component_energy=energies,
        ))
    save(out / "audio.json", examples)
    save(out / "receipts.json", receipts)
    save(out / "protocol.json", dict(
        cases=len(examples), final_region_ms=TAIL_MS, release_center_ms_before_word_end=CENTER_MS,
        fade_ms=FADE_MS, band_hz=[2200, 4900],
        intervention="Replace the existing band-pass component with short or spread same-seed noise. "
                     "The energy of this component is matched over the unfaded interior of the tail. "
                     "A separate gate attenuates the low component before the release.",
        stock_tail="Diagnostic swap only, with the complete stock target used as another positive control.",
        frozen="No target duration or samples before the final 90 ms are modified by the five interventions.",
    ))


def summarize(out):
    from media_library.unified_say_diagnostic_asr import tokens

    rows = {r["uid"]: r for r in load(out / "audio.json")}
    report, passed = {}, {}
    for judge in ("whisper", "wav2vec2"):
        grades = {(r["uid"], r["arm"]): r for r in load(out / f"{judge}.json")}
        if set(grades) != {(uid, arm) for uid in rows for arm in ARMS}:
            raise ValueError(f"Missing grades for {judge}")
        flags = {}
        report[judge] = {}
        for arm in ARMS:
            outcomes = {uid: tokens(grades[uid, arm]["transcript"])[-1:] for uid in rows}
            flags.update({(uid, arm): suffix == [rows[uid]["word"]] for uid, suffix in outcomes.items()})
            report[judge][arm] = dict(
                correct=sum(suffix == [rows[uid]["word"]] for uid, suffix in outcomes.items()),
                ends_in_s_spelling=sum(bool(suffix) and suffix[0].endswith(("s", "ss", "ce", "se"))
                                       for suffix in outcomes.values()),
                exact_sentence=sum(grades[uid, arm]["errors"] == 0 for uid in rows),
            )
        passed[judge] = flags
    joint = {arm: sum(all(result[uid, arm] for result in passed.values()) for uid in rows) for arm in ARMS}
    save(out / "scores.json", dict(cases=len(rows), judges=report, both_open=joint))
    row = next(iter(rows.values()))
    pause = np.zeros(extent(460), dtype=np.int16)
    order = (BASE, "spread", "burst", "closure_burst", "stock_tail", STOCK)
    write(out / "listen-endings.wav", RATE,
          np.concatenate([part for arm in order for part in (pcm(row["files"][arm]), pause)]))
    save(out / "listening.json", dict(uid=row["uid"], text=row["text"], order=order))
    print({judge: {arm: value["correct"] for arm, value in stats.items()} for judge, stats in report.items()},
          joint, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="stage", required=True)
    stage = stages.add_parser("render")
    stage.add_argument("oracle", type=Path)
    stage.add_argument("out", type=Path)
    stages.add_parser("grade").add_argument("out", type=Path)
    stages.add_parser("summarize").add_argument("out", type=Path)
    args = parser.parse_args()
    if args.stage == "render":
        render(args.oracle, args.out)
    elif args.stage == "grade":
        grade(args.out)
    else:
        summarize(args.out)
