"""Ablate equal-frequency spacing in the generated unvoiced source."""
import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read
from scipy.signal import hilbert, resample_poly

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import save
from .split_excitation import FRAMES, SplitProduction, measured_controls
from .word_production import BANK, RATE, WIDTH, sentence


class JitteredProduction(SplitProduction):
    def noise_frequencies(self, generator):
        grid = super().noise_frequencies(generator)
        spread = .48 * (grid[1] - grid[0])
        return grid + generator.uniform(-spread, spread, grid.size)


class BroadbandProduction(SplitProduction):
    def render_noise(self, count, phase_seed, envelope):
        size, hop = 256, 64
        window = np.sqrt(np.hanning(size))
        freq = np.fft.rfftfreq(size, 1/RATE)
        weights, gain = envelope(1, np.broadcast_to(freq, (count, freq.size)))
        source = np.random.default_rng(phase_seed).normal(size=count + size)
        total, divisor = np.zeros_like(source), np.zeros_like(source)
        bins = (freq >= 55) & (freq <= 3970)
        for first in range(0, count + size - hop, hop):
            stop = first + size
            if stop > len(source):
                break
            spectrum = weights[min(first, count - 1)] * bins
            energy = np.sqrt(2 * np.sum(spectrum**2) / size)
            z = np.fft.rfft(window * source[first:stop]) * spectrum / max(energy, 1e-8)
            total[first:stop] += window * np.fft.irfft(z, n=size)
            divisor[first:stop] += window**2
        center = slice(size//2, size//2 + count)
        return gain * total[center] / np.maximum(divisor[center], 1e-8)


def structured_lookup(path):
    with np.load(path) as data:
        tracks = np.zeros((len(data["keys"]), FRAMES, 2 * (WIDTH+1)+1), np.float32)
        for lane, start in (("harmonic", 0), ("noise", WIDTH+1)):
            fitted = data[f"{lane}_coefficients"] @ data[f"{lane}_basis"]
            tracks[:, :, start:start+WIDTH] = (fitted.reshape(-1, FRAMES, WIDTH)
                                               * data[f"{lane}_scale"] + data[f"{lane}_mean"])
        tracks[:, :, [WIDTH, 2*WIDTH+1, 2*WIDTH+2]] = data["contours"]
        return {(int(voice), word): track for (voice, word), track in zip(data["keys"], tracks)}


def stationary_probe(out, engines):
    grid = np.linspace(55, 3970, 166)
    lag = round(RATE / (grid[1] - grid[0]))
    weighted_bands = np.linspace(-.75, .75, WIDTH)
    controls = np.zeros((FRAMES, 2*(WIDTH+1)+1))
    controls[:, WIDTH] = -30
    controls[:, 2*WIDTH+1] = np.log(.1)
    controls[:, -1] = np.log(150)
    probes = []
    for name, engine in engines.items():
        for seed in range(12):
            controls[:, WIDTH+1:2*WIDTH+1] = np.roll(weighted_bands, seed)
            wave = engine.render(controls, RATE, seed)
            envelope = np.abs(hilbert(wave))[512:-512]
            probes.append(dict(source=name, seed=seed, rms=float(np.sqrt(np.mean(wave**2))),
                               envelope_correlation=float(np.corrcoef(envelope[:-lag], envelope[lag:])[0, 1])))
    save(out / "stationary-probe.json", dict(lag_samples=lag, lag_ms=1000*lag/RATE, probes=probes))
    time = np.arange(RATE)[:, None] / RATE
    same_phase = []
    for seed in range(12):
        phases = np.random.default_rng(seed).uniform(0, 1, grid.size)
        offsets = np.random.default_rng(seed+1000).uniform(-.48, .48, grid.size) * (grid[1]-grid[0])
        weights = np.exp(np.roll(np.linspace(-.75, .75, grid.size), seed))
        scores = {}
        for name, frequencies in (("grid", grid), ("jitter", grid + offsets)):
            wave = engines["grid"].oscillator(time * frequencies + phases) @ weights
            envelope = np.abs(hilbert(wave))[512:-512]
            scores[name] = float(np.corrcoef(envelope[:-lag], envelope[lag:])[0, 1])
        same_phase.append(dict(seed=seed, **scores))
    save(out / "identical-phase-probe.json", dict(lag_samples=lag, identical_initial_phases=True,
                                                trials=same_phase))
    controls[:, WIDTH+1:2*WIDTH+1] = weighted_bands
    examples = [resample_poly(engine.render(controls, 2 * RATE, 0), repair.RATE, RATE)
                for engine in engines.values()]
    silence = np.zeros(round(repair.RATE * .5))
    repair.emit(out / "stationary-example.wav",
                np.concatenate([examples[0], silence, examples[1], silence, examples[2]]))


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    base = Path("artifacts/resonance")
    previous = base / "split-excitation-1"
    capacity = base / "control-capacity-1"
    capacity_files = {row["uid"]: row["files"] for row in speech.load(capacity / "audio.json")}
    structured = structured_lookup(capacity / "source-specific-controls.npz")
    carriers = connected.samples(BANK / "connected-word-bank")
    source = {row["uid"]: row for row in speech.load(BANK / "fresh-50/candidates.json")}
    engines = {"grid": SplitProduction(), "jitter": JitteredProduction(), "broadband": BroadbandProduction()}
    stationary_probe(out, engines)
    measured = {}
    rows = []
    for ordinal, row in enumerate(speech.load(previous / "audio.json")):
        uid = row["uid"]
        spec = source[uid]
        voice = spec["voice_index"]
        words = repair.tokenise(spec["text"])
        for word in words:
            key = voice, word
            if key not in measured:
                measured[key] = measured_controls(timing.trim_unit(carriers[key]))
        paths = {name: row["files"][name] for name in ("recorded", "say", "split-measured")}
        paths["source-specific"] = capacity_files[uid]["source-specific"]
        for name, engine in engines.items():
            for control, lookup in (("measured", measured), ("structured", structured)):
                if name == "grid":
                    # Re-render the archived baseline and check for exact PCM equality.
                    original = paths["split-measured" if control == "measured" else "source-specific"]
                    wave = sentence(engine, spec, lambda word: lookup[voice, word], ordinal)
                    _, observed = read(original)
                    pcm = np.rint(np.clip(wave, -1, 1) * 32767).astype(np.int16)
                    if not np.array_equal(pcm, observed):
                        raise ValueError(f"Frozen baseline mismatch for {uid} {control}")
                    continue
                arm = f"{control}-{name}"
                wave = sentence(engine, spec, lambda word: lookup[voice, word], ordinal)
                path = out / f"{uid}-{arm}.wav"
                repair.emit(path, wave)
                paths[arm] = str(path)
        rows.append(dict(row, files=paths))
        if ordinal % 6 == 5:
            print(ordinal+1, "matched noise-source renders", flush=True)
    save(out / "audio.json", rows)
    save(out / "protocol.json", dict(cases=len(rows), stationary_trials_per_renderer=12,
         matched="Same controls, pitch renderer, trained resonance kernel, phase seeds and sentence timing",
         jitter="Same learned sine source and same nominal spectral spacing with sub-bin jitter. "
                "Drawing the offsets advances the seeded random stream before drawing phases.",
         broadband="Seeded Gaussian noise, shaped by the same envelopes in windowed FFT blocks",
         acoustic_probe="Noise-only analytic magnitude autocorrelation at the original frequency grid recurrence",
         no_inference_tts=True, voiced_lane_unchanged=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
