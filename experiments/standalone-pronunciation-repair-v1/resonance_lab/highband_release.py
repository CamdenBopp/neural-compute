"""Restore a generated upper speech band while freezing the low-band renderer."""
import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfiltfilt

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .control_capacity import fit_controls
from .experiment import save
from .word_production import BANK, SEED

FRAMES = 65
RANK = 16
RANGES = ((4000, 4450), (4450, 4850), (4850, 5230))
POSITIONS = np.linspace(0, 1, FRAMES)
FILTERS = [butter(4, band, btype="bandpass", fs=repair.RATE, output="sos") for band in RANGES]
LOWPASS = butter(8, 4000, fs=repair.RATE, output="sos")


def rms(signal):
    return np.sqrt(np.mean(signal**2))


def controls(clip):
    tracks = []
    samples = np.linspace(0, 1, len(clip))
    for band in FILTERS:
        upper = sosfiltfilt(band, clip)
        smooth = np.sqrt(np.maximum(uniform_filter1d(upper**2, size=67, mode="nearest"), 0))
        relative = np.interp(POSITIONS, samples, smooth) / max(rms(clip), 1e-6)
        tracks.append(np.log(np.maximum(relative, 1e-4)))
    return np.column_stack(tracks).astype(np.float32)


def extend(signal, intervals, words, voice, lookup, ordinal):
    output = signal.copy()
    for index, (word, (first, stop)) in enumerate(zip(words, intervals, strict=True)):
        size = stop-first
        rng = np.random.default_rng(SEED + ordinal*100 + index)
        scratch = np.zeros(size)
        tracks = lookup[voice, word]
        for band, track in zip(FILTERS, tracks.T, strict=True):
            background = sosfiltfilt(band, rng.standard_normal(size + 256))[128:-128]
            envelope = np.exp(np.interp(np.linspace(0, 1, size), POSITIONS, track))
            scratch += background * envelope / max(rms(background), 1e-6)
        # Retain the exact sentence schedule and original core at word joins.
        width = min(round(.002*repair.RATE), size//4)
        edge = .5-.5*np.cos(np.linspace(0, np.pi, width))
        scratch[:width] *= edge
        scratch[-width:] *= edge[::-1]
        output[first:stop] += scratch * rms(signal[first:stop])
    if np.max(abs(output)) > .999:
        raise ValueError("The wideband mix would clip. Review gain matching before scoring.")
    return output


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    bank = connected.samples(BANK/"connected-word-bank")
    keys = sorted(bank)
    all_controls = np.stack([controls(timing.trim_unit(bank[key])) for key in keys])
    fitted, checkpoint = fit_controls(all_controls, RANK)
    np.savez_compressed(out/"release-controls.npz", keys=np.array(keys).astype(str), **checkpoint)
    oracle = dict(zip(keys, all_controls))
    estimates = dict(zip(keys, fitted))
    archive = BANK/"fresh-50"
    specs = {row["uid"]:row for row in speech.load(archive/"candidates.json")}
    previous = Path("artifacts/resonance/noise-recurrence-2")
    rows = []
    for ordinal, row in enumerate(speech.load(previous/"audio.json")):
        uid = row["uid"]
        spec = specs[uid]
        voice = spec["voice_index"]
        words = repair.tokenise(spec["text"])
        paths = {name:row["files"][name] for name in ("say", "recorded", "structured-jitter")}
        base = speech.audio(paths["structured-jitter"])
        variants = {"wide-measured":extend(base, row["intervals"], words, voice, oracle, ordinal),
                    "wide-rank16":extend(base, row["intervals"], words, voice, estimates, ordinal),
                    "reference-lowpass":sosfiltfilt(LOWPASS, speech.audio(paths["say"]))}
        for name, signal in variants.items():
            path = out/f"{uid}-{name}.wav"
            repair.emit(path, signal)
            paths[name] = str(path)
        rows.append(dict(row, files=paths))
    save(out/"audio.json", rows)
    save(out/"protocol.json", dict(cases=len(rows), known_word_voice_cells=len(keys),
         bands_hz=RANGES, rank=RANK, frames=FRAMES, output_rate=repair.RATE,
         teacher="Relative RMS contours measured from independent carrier words, never the evaluation recordings.",
         generator="Independent seeded noise filtered into three bands, adjusted by the supplied envelopes.",
         control="Identical narrowband generated waveform is used in all three synthetic arms. The reference-lowpass "
                 "arm filters the native sentence at 4 kHz to test whether bandwidth alone accounts for its score.",
         no_recorded_waveforms_added_to_wide_arms=True, no_runtime_tts=True,
         log_contour_rmse=float(np.sqrt(np.mean((fitted - all_controls)**2)))))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
