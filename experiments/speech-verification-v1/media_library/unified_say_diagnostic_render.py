"""Create controlled speech swaps and a six-prompt inventory audit."""
import argparse
import json
from pathlib import Path

import mlx.core as mx
import numpy as np
from scipy.io.wavfile import read, write

from . import unified_core as core
from . import unified_say_voice as named
from . import unified_v2 as v2


def magnitude(pcm):
    waveform = pcm.astype(np.float64) / 32768
    padding = np.pad(waveform, core.FFT // 2, mode="reflect")
    indices = np.arange(0, len(waveform) + 1, core.HOP)[:, None] + np.arange(core.FFT)
    window = np.hanning(core.FFT + 1)[:-1]
    return np.log1p(8 * abs(np.fft.rfft(padding[indices] * window))).T


def emit(path, waveform):
    write(path, core.RATE, np.rint(np.clip(waveform, -1, 1) * 32767).astype("<i2"))


def oracle_full(pcm):
    direct = magnitude(pcm)
    # Keep native frames; cuts only bypass core.waveform's per-item duration cap.
    parts = [direct[:, start:start + 125] for start in range(0, direct.shape[-1], 125)]
    if len(parts) > 1 and parts[-1].shape[-1] < 13:
        parts[-2:] = [np.concatenate(parts[-2:], axis=-1)]
    return core.waveform(parts, [sp.shape[-1] * core.HOP / core.RATE for sp in parts])


def loaded(checkpoint, initial):
    vocabulary = json.loads((checkpoint / "vocabulary.json").read_text())
    voices = json.loads((checkpoint / "voices.json").read_text())
    main = named.SayVoice(len(vocabulary), len(voices))
    main.load_weights(str(checkpoint / "unified-say.safetensors"))
    base = v2.UnifiedV2(len(vocabulary))
    base.load_weights(str(initial))
    return main, base, vocabulary, voices


def inventory(out, checkpoint, bank, initial):
    main, _, vocab, voices = loaded(checkpoint, initial)
    heldout = [r for r in json.loads((bank / "prompts.json").read_text()) if r["split"] == "test"]
    target = out / "inventory"
    (target / "model").mkdir(parents=True, exist_ok=True)
    rows = []
    for i, voice in enumerate(voices):
        for row in heldout:
            uid = f"{i:03d}-{row['id']}"
            teacher = bank / "voices" / f"{voice['index']:03d}" / (row["id"] + ".wav")
            model = target / "model" / f"{uid}.wav"
            named.emit(main, row["text"], vocab, i, model)
            rows.append(dict(uid=uid, voice=voice["name"], id=row["id"], text=row["text"],
                             files={"say-batch": str(teacher), "model": str(model)}))
    (target / "audio.json").write_text(json.dumps(rows, indent=2))
    print(len(rows), "matched inventory pairs", flush=True)


def render(out, checkpoint, bank, initial):
    main, base, vocab, voices = loaded(checkpoint, initial)
    rows = json.loads((out / "manifest.json").read_text())
    arms = ("oracle-full", "oracle-word", "teacher-spectrum", "teacher-timing",
            "prefix-oracle", "suffix-oracle", "model", "model-with-lead-in", "initial-v2")
    for arm in arms:
        (out / arm).mkdir(exist_ok=True)
    for row in rows:
        uid = row["uid"]
        direct = out / "direct" / f"{uid}.wav"
        rate, pcm = read(direct)
        assert rate == core.RATE
        with np.load(out / "direct" / f"{uid}.npz", allow_pickle=False) as data:
            teacher = core.interpolate(data["spectra"], core.SPEECH_FRAMES)
            times = data["durations"]
        ids, flags = tuple(mx.array(x) for x in core.speech_inputs(row["text"], 1, vocab))
        i = row["voice_index"]
        spectra, log_duration = main.named_speech(ids, flags, mx.full((len(ids),), i, dtype=mx.int32))
        predicted = np.array(spectra)
        estimates = np.exp(np.clip(np.array(log_duration), -3, 1))
        baseline = np.array(base("speech", (ids, flags)))
        first = predicted.copy()
        last = predicted.copy()
        first[:2], last[-2:] = teacher[:2], teacher[-2:]
        audio = core.waveform(predicted, estimates)
        waveforms = {
            "oracle-full": oracle_full(pcm),
            "oracle-word": core.waveform(teacher, times),
            "teacher-spectrum": core.waveform(teacher, estimates),
            "teacher-timing": core.waveform(predicted, times),
            "prefix-oracle": core.waveform(first, times),
            "suffix-oracle": core.waveform(last, times),
            "model": audio,
            "model-with-lead-in": np.r_[np.zeros(round(core.RATE * .18)), audio],
            "initial-v2": core.waveform(baseline[:, :-1].reshape(teacher.shape), np.exp(baseline[:, -1])),
        }
        for arm, signal in waveforms.items():
            emit(out / arm / f"{uid}.wav", signal)
        bank_file = bank / "voices" / f"{voices[i]['index']:03d}" / (row["id"] + ".wav")
        row.update(files={"say-direct": str(direct), "say-batch": str(bank_file),
                          **{arm: str(out / arm / f"{uid}.wav") for arm in arms}},
                   predicted_durations=estimates.tolist(), teacher_durations=times.tolist(),
                   spectrum_rmse_by_word=np.sqrt(np.mean((predicted-teacher)**2, axis=(1, 2))).tolist())
    (out / "audio.json").write_text(json.dumps(rows, indent=2))
    print(len(rows), "utterances rendered in", len(arms), "diagnostic conditions", flush=True)


def partial(out, checkpoint, bank, initial):
    main, _, vocab, _ = loaded(checkpoint, initial)
    target = out / "spectral"
    target.mkdir(exist_ok=True)
    rows = json.loads((out / "audio.json").read_text())
    frequency = np.arange(core.BANDS) * core.RATE / core.FFT
    high = np.clip((frequency - 1350) / 300, 0, 1)[None, :, None]
    time = np.arange(core.SPEECH_FRAMES)
    onset = np.clip((13 - time) / 3, 0, 1)[None, None, :]
    offset = onset[:, :, ::-1]
    middle = np.clip((7 - abs(time - 23.5)) / 3, 0, 1)[None, None, :]
    masks = {"restore-low-band": 1-high, "restore-high-band": high, "restore-onsets": onset,
             "restore-middle": middle, "restore-offsets": offset}
    for arm in masks:
        (target / arm).mkdir(exist_ok=True)
    for row in rows:
        uid = row["uid"]
        with np.load(out / "direct" / f"{uid}.npz", allow_pickle=False) as data:
            teacher = core.interpolate(data["spectra"], core.SPEECH_FRAMES)
            duration = data["durations"]
        ids, flags = tuple(mx.array(x) for x in core.speech_inputs(row["text"], 1, vocab))
        value, _ = main.named_speech(ids, flags, mx.full((len(ids),), row["voice_index"], dtype=mx.int32))
        predicted = np.array(value)
        files = {arm:row["files"][arm] for arm in ("teacher-timing", "oracle-word")}
        for arm, mask in masks.items():
            corrected = predicted + mask * (teacher - predicted)
            output = target/arm/(uid+".wav")
            emit(output, core.waveform(corrected, duration))
            files[arm] = str(output)
        row["files"] = files
    (target/"audio.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("checkpoint", type=Path)
    cli.add_argument("bank", type=Path)
    cli.add_argument("initial", type=Path)
    cli.add_argument("--inventory", action="store_true")
    cli.add_argument("--spectral-only", action="store_true")
    args = cli.parse_args()
    operation = partial if args.spectral_only else inventory if args.inventory else render
    operation(args.out, args.checkpoint, args.bank, args.initial)
