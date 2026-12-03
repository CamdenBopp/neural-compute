"""Independently audit short consonant transients on equal-energy render pairs."""
import argparse
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt

from media_library.unified_speech_strategy import audio, load, save
from media_library.unified_speech_word_repair import RATE

BANDS = ((850, 1600), (1600, 2700), (2700, 4000), (4000, 5200))
FILTERS = [butter(4, band, btype="bandpass", fs=RATE, output="sos") for band in BANDS]
BURST = round(.006 * RATE)
CLOSURE = round(.012 * RATE)
TERMS = ("peak_fraction", "peak_over_previous_db")


def db_ratio(a, b):
    return float(10 * np.log10(max(a, 1e-12) / max(b, 1e-12)))


def burst_features(signal, span):
    start, stop = span
    if not 0 <= start < stop <= len(signal) or stop-start < BURST:
        raise ValueError(f"Invalid release search span: {span}")
    # Padding from the actual surrounding signal is important in connected speech.
    before = max(0, start - round(.04 * RATE))
    after = min(len(signal), stop + round(.04 * RATE))
    bands = np.array([sosfiltfilt(f, signal[before:after]) for f in FILTERS])
    energy = bands[:, start-before:stop-before]**2
    short = np.lib.stride_tricks.sliding_window_view(energy, BURST, axis=1).sum(axis=(0, 2))
    peak = int(np.argmax(short))
    burst = energy[:, peak:peak+BURST].sum(axis=1)
    absolute = start + peak
    earlier = bands[:, max(0, absolute-before-CLOSURE):absolute-before]**2
    previous_mean = earlier.sum(axis=0).mean() if earlier.shape[1] else 0.
    return dict(peak_ms=(peak + (BURST-1)/2) * 1000 / RATE,
                peak_fraction=float(short[peak] / max(energy.sum(), 1e-12)),
                peak_over_previous_db=db_ratio(short[peak] / BURST, previous_mean),
                peak_band_fractions=(burst / max(burst.sum(), 1e-12)).tolist())


def summarize(rows):
    """Strict wins and ties avoid turning rounding or equal PCM into a result."""
    out = {}
    for level in ("render", "isolated_edit"):
        out[level] = {}
        for competitor in ("spread", "absent") if level == "render" else ("spread",):
            out[level][competitor] = {}
            for term in TERMS:
                difference = np.array([r[level]["timed"][term]-r[level][competitor][term] for r in rows])
                out[level][competitor][term] = dict(strict_wins=int((difference > 1e-9).sum()),
                                                      ties=int((abs(difference) <= 1e-9).sum()),
                                                      median_delta=float(np.median(difference)))
    out["timing_error_ms"] = {
        level: float(np.median([abs(row[level]["timed"]["peak_ms"] - row["commanded_ms"]) for row in rows]))
        for level in ("render", "isolated_edit")}
    out["near_matched_isolated_energy"] = sum(abs(row["isolated_energy_ratio_db"]) <= 1 for row in rows)
    return out


def score_recognition(rows, score):
    data = {(r["uid"], r["arm"]): r for r in load(score / "grades.json")}
    out = {}
    for judge in ("phonetic", "grapheme"):
        comparisons = []
        for row in rows:
            if row["family_arm"] != "intended":
                continue
            a = data[row["uid"], "intended-timed"][judge]
            b = data[row["uid"], "intended-spread"][judge]
            comparisons.append((a, b))
        out[judge] = dict(n=len(comparisons),
                          timed_correct=sum(a > 0 for a, _ in comparisons),
                          spread_correct=sum(b > 0 for _, b in comparisons),
                          improved_margin=sum(a > b for a, b in comparisons))
    return out


def run(renders, recognizers, reference, probe, out):
    results = []
    for row in load(renders / "audio.json"):
        for arm, receipt in row["release_receipts"].items():
            span = receipt["sample_span"]
            base = audio(row["files"][arm])
            timed = audio(row["files"][arm + "-timed"])
            spread = audio(row["files"][arm + "-spread"])
            if len(base) != len(timed) or len(base) != len(spread):
                raise ValueError(f"Expected a synchronized intervention for {row['uid']} {arm}")
            edits = dict(timed=timed-base, spread=spread-base)
            a, b = span
            energies = {k: float(np.sum(v[a:b]**2)) for k, v in edits.items()}
            results.append(dict(uid=row["uid"], voice=row["voice"], family_arm=arm,
                                word=row["word" if arm=="intended" else "alternate"],
                                phoneme=(row["expected"] if arm == "intended" else row["competitor"])[
                                    row["changed_phone"]],
                                commanded_ms=receipt["burst_center_seconds"]*1000,
                                render={key:burst_features(signal, span) for key, signal in
                                        dict(absent=base, timed=timed, spread=spread).items()},
                                isolated_edit={k:burst_features(signal, span) for k, signal in edits.items()},
                                isolated_energy_ratio_db=db_ratio(energies["timed"], energies["spread"])))
    positions = load(probe / "protocol.json")["positions"]
    example = next(row for row in load(reference / "audio.json") if row["uid"] == "new-17")
    focus = {arm:{word:burst_features(audio(example["files"][arm]), span)
                  for word, span in positions.items()}
             for arm in ("say", "reference-lowpass", "structured-jitter", "wide-measured")}
    out.mkdir(parents=True, exist_ok=False)
    report = dict(paired_edits=len(results), independent_utterances=len({row["uid"] for row in results}),
                  measurements=summarize(results), independent_recognition=score_recognition(results, recognizers),
                  map_gate_focus=focus, bands_hz=BANDS, window_ms=BURST*1000/RATE,
                  protocol="Known phone or word-end search regions. Analysis sees only the waveform and region. "
                           "Peak fraction is the maximum 6 ms band energy divided by total region energy. "
                           "The placement benchmark uses the procedural intervention receipt as its label. "
                           "The map/gate measurements are descriptive without human release annotations.")
    save(out / "scores.json", report)
    save(out / "measurements.json", results)
    print(report["paired_edits"], report["measurements"], report["independent_recognition"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    root = Path("artifacts/resonance")
    parser.add_argument("--renders", type=Path, default=root/"stop-release-2")
    parser.add_argument("--recognizers", type=Path, default=root/"stop-release-audit-2")
    parser.add_argument("--reference", type=Path, default=root/"highband-release-1")
    parser.add_argument("--probe", type=Path, default=root/"release-probe-1")
    args = parser.parse_args()
    run(args.renders, args.recognizers, args.reference, args.probe, args.out)
