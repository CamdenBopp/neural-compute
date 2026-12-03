"""Test closed-loop spectral repair on held-out human and resynthesized speech."""
import argparse
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from scipy.signal import welch

from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import infer, save, train
from .human_controls import register, source_audio

BANDS = np.geomspace(160, 3700, 19)
CENTERS = np.sqrt(BANDS[:-1] * BANDS[1:])
PAD = 512
ITERATIONS = 4


def modes(freq):
    f = np.asarray(freq)
    return np.stack([np.ones_like(f), np.clip(np.log2(np.maximum(f, 160) / 850) / 2, -1, 1),
                     np.exp(-.5 * (np.log2(np.maximum(f, 100) / 510) / .52)**2),
                     np.exp(-.5 * (np.log2(np.maximum(f, 100) / 2450) / .47)**2)], axis=-1)


def channel(audio, state):
    padded = np.pad(audio, PAD)
    frequency = np.fft.rfftfreq(len(padded), 1 / repair.RATE)
    gain = np.exp(modes(frequency) @ state)
    return np.fft.irfft(np.fft.rfft(padded) * gain, n=len(padded))[PAD:-PAD]


def spectrum(audio, bands=BANDS, nfft=2048):
    f, power = welch(audio, fs=repair.RATE, nperseg=512, nfft=nfft)
    return .5 * np.log([max(np.mean(power[(f >= lower) & (f < upper)]), 1e-14)
                       for lower, upper in zip(bands[:-1], bands[1:])])


def observer():
    return nn.Sequential(nn.Linear(len(CENTERS), 48), nn.GELU(), nn.Linear(48, 32),
                         nn.GELU(), nn.Linear(32, 4))


def fit(clips, seed):
    rng = np.random.default_rng(seed)
    mx.random.seed(seed)
    x, y = [], []
    for clip in clips:
        target = spectrum(clip)
        for state in rng.uniform(-.45, .45, size=(24, 4)):
            x.append(spectrum(channel(clip, state)) - target)
            y.append(state)
    net = observer()
    loss = train(net, np.asarray(x), np.asarray(y), steps=1050, lr=.002)
    return net, loss


def observe_loop(target, clean, hidden, estimate):
    command = np.zeros(4)
    profile = spectrum(target)
    # The independent score uses a different band grid and FFT size.
    audit_bands = np.geomspace(170, 3650, 25)
    witness = spectrum(target, audit_bands, 4096)
    trace = []
    for step in range(ITERATIONS + 1):
        actual = hidden + command
        wave = channel(clean, actual)
        difference = spectrum(wave) - profile
        audit = spectrum(wave, audit_bands, 4096) - witness
        prediction = estimate(difference)
        trace.append(dict(step=step, spectral_mae_db=float(np.mean(abs(audit)) * 20 / np.log(10)),
                          state_mae=float(np.mean(abs(actual))), command=command.tolist(),
                          observation=prediction.tolist()))
        if step < ITERATIONS:
            command = np.clip(command - .76 * np.clip(prediction, -.48, .48), -1.6, 1.6)
    return wave, trace


def emit_trial(out, uid, signals):
    maximum = max(float(np.max(abs(wave))) for wave in signals.values())
    scale = min(1, .95 / max(maximum, 1e-8))
    files = {}
    for name, wave in signals.items():
        path = out / f"{uid}-{name}.wav"
        repair.emit(path, wave * scale)
        files[name] = str(path)
    return files, scale


def run(out, seed):
    out.mkdir(parents=True, exist_ok=False)
    training, _ = register()
    inputs = [source_audio(path) for path in training]
    model, loss = fit(inputs, seed)
    model.save_weights(str(out / "observer.safetensors"))
    analytical = np.linalg.pinv(modes(CENTERS))
    methods = {"proportional-dsp": lambda difference: analytical @ difference,
               "learned-observer": lambda difference: infer(model, difference[None, :])[0]}
    rng = np.random.default_rng(seed + 31)
    archive = Path("artifacts/resonance/human-controls-1")
    trials, rows = [], []
    for row in speech.load(archive / "audio.json"):
        uid = row["uid"]
        reference = speech.audio(row["files"]["human"])
        generated = speech.audio(row["files"]["learned_basis_14"])
        signals = {"human":reference, "clean-resynthesis":generated}
        for amplitude, scope in ((.42, "interpolation"), (.85, "large-distortion")):
            # Signs vary independently. The harder split keeps every coefficient beyond training magnitude.
            hidden = rng.choice([-1, 1], 4) * rng.uniform(amplitude*.73, amplitude, 4)
            if scope == "large-distortion":
                signals["distorted-resynthesis"] = channel(generated, hidden)
            for domain, signal, target in (("held-human", reference, reference),
                                           ("held-resynthesis", generated, generated),
                                           ("match-human-reference", generated, reference)):
                for method, estimate in methods.items():
                    wave, trace = observe_loop(target, signal, hidden, estimate)
                    trials.append(dict(uid=uid, scope=scope, domain=domain, method=method,
                                       hidden=hidden.tolist(), trace=trace))
                    if scope=="large-distortion" and domain!="held-human":
                        arm = method if domain=="held-resynthesis" else f"{method}-human-target"
                        signals[arm] = wave
        files, scale = emit_trial(out, uid, signals)
        rows.append(dict(uid=uid, text=row["text"], group=row["group"], voice=row["voice"],
                         playback_scale=scale, files=files))
        print(uid, "finished both distortion ranges", flush=True)
    save(out / "audio.json", rows)
    save(out / "traces.json", trials)
    summaries = []
    for domain, scope, method in sorted({(r["domain"],r["scope"],r["method"]) for r in trials}):
        selected = [r["trace"] for r in trials if (r["domain"],r["scope"],r["method"])==(domain,scope,method)]
        summary = {mode: [float(np.mean([trace[i][mode] for trace in selected]))
                          for i in range(ITERATIONS+1)] for mode in ("spectral_mae_db","state_mae")}
        summaries.append(dict(domain=domain, scope=scope, method=method, cases=len(selected), **summary))
    save(out / "results.json", dict(seed=seed, observer_training_loss=loss, results=summaries))
    save(out / "protocol.json", dict(seeds=[seed], training_utterances=[str(p) for p in training],
         analyzer="Waveform Welch spectra and 18 log-power bands. The learned and DSP observers see the same differences.",
         repair="Observe after each output. Apply the same bounded proportional action to the estimated deviation.",
         plant="Four stationary log-spectrum modes. The planted shifts and candidate corrections enter additively in log gain.",
         reference="Target is a stored clean spectral profile or the human reference profile. "
                   "Neither observer receives the planted coefficients at inference.",
         limits="One reader across two works. Tooling tests spectral equalization of frozen resynthesis. "
                "It does not repair phoneme order, pitch or articulation, or read from a text-only target.",
         independent_score="24 different band definitions and independently sampled FFT bins. This is still a spectral metric.",
         wav_export="One shared attenuation factor per utterance, if needed to prevent digital clipping. "
                    "Spectral feedback and traces run before playback scaling."))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--seed", type=int, default=21049)
    args = parser.parse_args()
    run(args.out, args.seed)
