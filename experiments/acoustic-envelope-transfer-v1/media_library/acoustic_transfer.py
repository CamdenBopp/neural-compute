"""Reuse image-derived programs to synthesize smooth, independently scored gain envelopes."""
import argparse
import json
import tempfile
import wave
from pathlib import Path

import numpy as np

from . import invent_routines as study

SAMPLE_RATE = 8192
HARMONICS = 8
LIMITS = dict(envelope_error=0.01, depth_error=0.005, unexpected_energy=0.0001)
PHASE = np.arange(SAMPLE_RATE) / SAMPLE_RATE


def coefficients(values):
    bands = np.fft.rfft(values.astype(float))[1:HARMONICS + 1] / len(values)
    # Bound the delivered gain within [0.34, 0.90] without hard clipping.
    return 0.14 * bands / max(np.abs(bands).sum(), 1e-12)


def render(program, carrier, modulation):
    bands = coefficients(study.execute(program, study.EVAL))
    basis = np.exp(2j * np.pi * np.outer(PHASE * modulation, np.arange(1, HARMONICS + 1)))
    gain = 0.62 + 2 * (basis @ bands).real
    return quantize(gain * np.sin(2 * np.pi * carrier * PHASE))


def target_envelope(values, modulation):
    # Build the reference on the audio grid by inverse Fourier synthesis.
    # This path uses the task's values and has no access to the candidate program.
    spectrum = np.zeros(SAMPLE_RATE // 2 + 1, dtype=complex)
    spectrum[0] = 0.62 * SAMPLE_RATE
    spectrum[np.arange(1, HARMONICS + 1) * modulation] = coefficients(values) * SAMPLE_RATE
    return np.fft.irfft(spectrum, n=SAMPLE_RATE)


def quantize(samples):
    return np.rint(np.clip(samples, -1, 1) * 32767).astype("<i2")


def verify(pcm, reference, carrier, modulation):
    spectrum = np.fft.rfft(pcm.astype(float) / 32767)
    power = np.abs(spectrum) ** 2
    offsets = np.arange(-HARMONICS, HARMONICS + 1) * modulation
    allowed = carrier + offsets
    # Demodulate the allowed sidebands to recover the time-varying gain.
    gain_spectrum = np.zeros(SAMPLE_RATE, dtype=complex)
    gain_spectrum[offsets] = 2j * spectrum[allowed]
    gain = np.fft.ifft(gain_spectrum).real
    unexpected = power.copy()
    unexpected[allowed] = 0
    reference_bands = np.abs(np.fft.rfft(reference - reference.mean()))
    gain_bands = np.abs(np.fft.rfft(gain - gain.mean()))
    measured = dict(
        pitch_hz=int(power.argmax()),
        envelope_peak_hz=int(gain_bands.argmax()),
        envelope_error=float(np.sqrt(np.mean((gain - reference) ** 2))),
        depth_error=float(abs(np.std(gain) - np.std(reference))),
        unexpected_energy=float(unexpected.sum() / max(power.sum(), 1e-12)),
        clipped=bool(np.max(np.abs(pcm.astype(int))) >= 32767),
    )
    checks = dict(
        pitch=measured["pitch_hz"] == carrier,
        envelope_rate=measured["envelope_peak_hz"] == reference_bands.argmax(),
        unclipped=not measured["clipped"],
        **{key: measured[key] <= limit for key, limit in LIMITS.items()},
    )
    return dict(passed=bool(all(checks.values())), checks={key: bool(value) for key, value in checks.items()}, **measured)


def controls(target, carrier, modulation):
    tone = np.sin(2 * np.pi * carrier * PHASE)
    reference = target_envelope(target, modulation)
    correct = reference * tone
    examples = {
        "reference": correct,
        "wrong_pitch": reference * np.sin(2 * np.pi * (carrier + 11) * PHASE),
        "wrong_envelope_rate": target_envelope(target, modulation + 1) * tone,
        "reduced_depth": (0.62 + 0.25 * (reference - 0.62)) * tone,
        "reversed_envelope": (1.24 - reference) * tone,
        "added_harmonic": correct + 0.08 * np.sin(2 * np.pi * 3 * carrier * PHASE),
        "clipped": correct * 6,
        "silence": np.zeros_like(correct),
    }
    return {name: verify(quantize(samples), reference, carrier, modulation) for name, samples in examples.items()}


def write_wav(path, samples):
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        output.writeframes(samples.tobytes())


def run(source):
    destination = source.parent.parent / "acoustic-transfer"
    destination.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="gain-", dir=destination))
    original = json.loads((source / "results.json").read_text())
    (out / "protocol.json").write_text(json.dumps(dict(
        source=str(source.resolve()), limits=LIMITS, sample_rate=SAMPLE_RATE,
        harmonics=HARMONICS, caps=[1100, 1300], trials_per_task=2,
        carrier_bands=[[180, 450], [500, 850]], modulation_band=[3, 8],
        task_input="32 desired unsigned-byte gain keyframes at the original probe phases",
        score="held-out PCM against the independently constructed acoustic specification",
    ), indent=2))
    trial_specs = []
    for row in original:
        rng = np.random.default_rng([row["seed"], 241207])
        for index, case in enumerate(row["tests"]):
            target = study.execute(case["task"], study.EVAL)
            pairs = [(int(rng.integers(low, high + 1)), int(rng.integers(3, 9)))
                     for low, high in ((180, 450), (500, 850))]
            trial_specs.append((row, index, target, pairs))

    control_rows = [dict(seed=row["seed"], task=index, carrier=carrier, modulation=modulation,
                         outcomes=controls(target, carrier, modulation))
                    for row, index, target, pairs in trial_specs for carrier, modulation in pairs]
    (out / "controls.json").write_text(json.dumps(control_rows))
    for row in control_rows:
        for name, result in row["outcomes"].items():
            if result["passed"] != (name == "reference"):
                raise RuntimeError(f"Acoustic control {name} misclassified: {row}")

    examples = set()
    models = {}
    rows = []
    for row, index, target, pairs in trial_specs:
        seed = row["seed"]
        if seed not in models:
            net = study.model()
            net.load_weights(str(source / f"base-{seed}.safetensors"))
            models[seed] = net
        seen = target[study.PROBES]
        prior = study.probabilities(models[seed], seen)
        trials = [(carrier, modulation, target_envelope(target, modulation))
                  for carrier, modulation in pairs]
        for arm, library in (
            ("primitive_only", ()),
            ("random_routine", row["sham"]),
            ("image_library", row["library"]),
        ):
            program, calls, candidates, primitive_calls = study.search(
                seen, prior, tuple(map(tuple, library)), 1100, 1300
            )
            scores = []
            for carrier, modulation, reference in trials:
                if program is None:
                    continue
                pcm = render(program, carrier, modulation)
                result = verify(pcm, reference, carrier, modulation)
                scores.append(dict(carrier=carrier, modulation=modulation, **result))
            passed = len(scores) == len(trials) and all(result["passed"] for result in scores)
            if passed and arm == "image_library" and seed not in examples and any(len(call) > 1 for call in calls):
                carrier, modulation, reference = trials[0]
                write_wav(out / f"carrier-{seed}.wav", quantize(0.62 * np.sin(2 * np.pi * carrier * PHASE)))
                write_wav(out / f"reference-{seed}.wav", quantize(reference * np.sin(2 * np.pi * carrier * PHASE)))
                write_wav(out / f"generated-{seed}.wav", render(program, carrier, modulation))
                examples.add(seed)
            rows.append(dict(seed=seed, task=index, arm=arm, program=program, calls=calls,
                             candidates=candidates, primitive_calls=primitive_calls, trials=scores, passed=passed))

    (out / "results.json").write_text(json.dumps(rows))
    summary = {}
    for arm in ("primitive_only", "random_routine", "image_library"):
        selected = [row for row in rows if row["arm"] == arm]
        summary[arm] = dict(passed=sum(row["passed"] for row in selected), tasks=len(selected),
                            rendered=sum(bool(row["trials"]) for row in selected),
                            clips_passed=sum(score["passed"] for row in selected for score in row["trials"]),
                            routine_used=sum(row["passed"] and any(len(call) > 1 for call in row["calls"])
                                             for row in selected))
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(out, summary, "control suites", len(control_rows), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    run(parser.parse_args().source)
