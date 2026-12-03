"""Separate the standalone ending's magnitude prediction from waveform reconstruction."""
import argparse
from hashlib import sha256
from importlib import import_module
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write
import torch
import torch.nn.functional as F

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE, time_scale, tokenise
from .final_stop_shape import pcm
from .standalone_coda_repair import acoustic, archived_model, CODA_CONTRASTS
from .standalone_ending_swap import splice

CONTROLS = ("generated", "stock", "stock_ending_fixed_duration")
ARMS = ("measured_magnitude", "measured_from_native_frames", "predicted_magnitude",
        "predicted_with_stock_phase", "full_renderer_measured_magnitude")


def resize(spectrum, frames):
    return F.interpolate(spectrum[None], frames, mode="linear", align_corners=True)[0]


def logmag(spectrum):
    return torch.log1p(8 * spectrum.abs())


def rms(wave):
    return np.sqrt(np.mean(np.square(wave.astype(np.float64))))


def level(wave, reference):
    gain = rms(reference) / rms(wave)
    return wave * min(gain, 32766 / max(abs(wave)))


@torch.inference_mode()
def prepare(panel, swap, out):
    _, module, model = archived_model(panel)
    analysis = import_module("evaluate_batch")
    fft, window = analysis.fft, analysis.window
    teacher_frames = import_module("fit_voices").frames
    transform = dict(n_fft=fft, hop_length=module.hop, window=window, center=True)

    def stft(wave):
        return torch.stft(torch.as_tensor(wave, dtype=torch.float32) / 32768, **transform,
                          return_complex=True)

    receipts = {r["uid"]: r for r in load(swap / "receipts.json")}
    out.mkdir(parents=True, exist_ok=False)
    rows, diagnostics = [], []
    for row in load(swap / "audio.json"):
        uid, voice, text = row["uid"], row["voice_index"], row["text"]
        info = receipts[uid]
        cut = info["generated_cut"]
        baseline_path = row["files"]["generated"]
        baseline = pcm(baseline_path)
        if sha256(Path(baseline_path).read_bytes()).hexdigest() != info["sha256"]["generated"]:
            raise ValueError(f"The baseline waveform changed on {uid}")
        reference = pcm(row["files"]["stock"])[info["stock_cut"]:info["stock_end"]]
        count = len(baseline) - cut
        fixed_stock = time_scale(reference.astype(np.float64), count)
        stft_measured = stft(fixed_stock)
        verified = torch.istft(stft_measured, **transform, length=count).numpy() * 32768
        roundtrip = splice(baseline[:cut], verified)
        archived_stock = pcm(row["files"]["stock_ending_fixed_duration"])
        quant_error = int(np.max(np.abs(roundtrip.astype(np.int32) - archived_stock.astype(np.int32))))
        if quant_error > 1 or not np.array_equal(roundtrip[:cut], baseline[:cut]):
            raise ValueError(f"Complex STFT does not reproduce the duration-matched donor on {uid}")

        spectra, duration = acoustic(module, model, row)
        spectra = model.bank.correct(spectra, text, voice)
        lengths = (duration * RATE / module.hop).round().int().tolist()
        expanded = module.expand(spectra, lengths)
        total = len(baseline)
        predicted = resize(spectra[-1], stft_measured.shape[-1]).clamp(0, 9)
        measured = logmag(stft_measured)
        measured_native = resize(logmag(stft(reference)), teacher_frames)

        def full_renderer(spectra):
            wave = module.waveform(spectra, total / RATE)
            return module.apply_gain(module.norm(wave), model.gain[str(voice)]["alpha"])

        replay = np.rint(32767 * np.clip(full_renderer(expanded), -1, 1)).astype(np.int16)
        if not np.array_equal(replay, baseline):
            raise ValueError(f"Unchanged production rendering did not reproduce {uid}")
        stock_context = expanded.clone()
        stock_context[:, -lengths[-1]:] = resize(measured, lengths[-1])
        reference_phase = torch.polar(torch.ones_like(measured), torch.angle(stft_measured))
        predicted_complex = torch.istft((predicted.expm1() / 8) * reference_phase,
                                        **transform, length=count)
        suffix = {
            "measured_magnitude": module.waveform(measured, count / RATE),
            "measured_from_native_frames": module.waveform(measured_native, count / RATE),
            "predicted_magnitude": module.waveform(predicted, count / RATE),
            "predicted_with_stock_phase": predicted_complex.numpy(),
            "full_renderer_measured_magnitude": full_renderer(stock_context)[cut:],
        }

        files = {arm: row["files"][arm] for arm in CONTROLS}
        for arm, wave in suffix.items():
            if len(wave) != count:
                raise ValueError(f"Target length changed on {uid} / {arm}")
            path = out / f"{uid}-{arm}.wav"
            leveled = level(wave, fixed_stock)
            write(path, RATE, splice(baseline[:cut], leveled))
            files[arm] = str(path)
            final = pcm(path)
            if len(final) != total or not np.array_equal(final[:cut], baseline[:cut]):
                raise ValueError(f"Prefix or length changed on {uid} / {arm}")
            estimate = stft(leveled).abs()
            reference_mag = stft_measured.abs()
            diagnostics.append(dict(uid=uid, arm=arm, cut=cut, count=count,
                                    stock_roundtrip_pcm_max_difference=quant_error,
                                    rms_ratio=rms(leveled) / rms(fixed_stock),
                                    mag_relative_error=float((estimate - reference_mag).norm() /
                                                             reference_mag.norm()),
                                    sha256=sha256(path.read_bytes()).hexdigest()))
        rows.append(dict(row, files=files))
    save(out / "audio.json", rows)
    save(out / "measurements.json", diagnostics)
    save(out / "protocol.json", dict(cases=len(rows), fft=fft, hop=module.hop, teacher_frames=teacher_frames,
        prefix="Every valid comparison except the complete stock control keeps the original generated prefix.",
        waveform="The isolated arms and the full-utterance arm use the original standalone waveform function. "
                 "The measured-phase alternate directly inverts the complex STFT with no phase iterations.",
        level="New endings are matched to the duration-matched stock tail's RMS, with a peak cap before the join.",
        control="Complex analysis/inversion of the stock donor is checked samplewise against the archived swap.",
        holdout="All 24 Ava texts from the existing sentence-ending swap. Reference components are oracle inputs."))


def grade(swap, out, judge):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows = load(out / "audio.json")
    controls = [r for r in load(swap / f"{judge}.json") if r["arm"] in CONTROLS]
    fresh = [dict(r, files={k: r["files"][k] for k in ARMS}) for r in rows]
    if judge == "whisper":
        raw = out / "whisper-new.json"
        try:
            whisper_grades(fresh, raw, "base.en.pt", "mps")
        except RuntimeError:
            whisper_grades(fresh, raw, "base.en.pt", "cpu")
        newer = load(raw)
    else:
        newer = recognize_ctc(fresh, batch_exact_lengths=True)
    save(out / f"{judge}.json", controls + newer)


def phone_audit(swap, out):
    from .phone_contrast_score import run

    folder = out / "phone-crops"
    folder.mkdir(exist_ok=True)
    cuts = {r["uid"]: r for r in load(swap / "receipts.json")}
    pad = round(.08 * RATE)
    crops = []
    for row in load(out / "audio.json"):
        uid = row["uid"]
        word = tokenise(row["text"])[-1]
        if word not in CODA_CONTRASTS:
            continue
        expected = list(CODA_CONTRASTS[word])
        files = {}
        for arm, path in row["files"].items():
            cut = cuts[uid]["stock_cut" if arm == "stock" else "generated_cut"]
            dest = folder / f"{uid}-{arm}.wav"
            write(dest, RATE, np.pad(pcm(path)[cut:], (pad, pad)))
            files[arm] = str(dest)
        crops.append(dict(row, files=files, word=word, alternate=f"{word} without its final phoneme",
                          expected=expected, competitor=expected[:-1], prefix_options=[[]]))
    save(folder / "audio.json", crops)
    run(folder, folder, out / "phone-contrasts", synthetic_only=True, match_arm="generated",
        exact_lengths=True, audit_outputs=True)


def summarize(out):
    rows = {r["uid"]: r for r in load(out / "audio.json")}
    grades = {}
    for judge in ("whisper", "grapheme"):
        panel = load(out / f"{judge}.json")
        grades[judge] = {(r["uid"], r["arm"]): r for r in panel}
        if len(panel) != len(rows) * len((*CONTROLS, *ARMS)) or set(grades[judge]) != {
            (uid, arm) for uid, row in rows.items() for arm in row["files"]
        }:
            raise ValueError(f"Incomplete grades from {judge}")
    scores, decisions = {}, {}
    for arm in (*CONTROLS, *ARMS):
        final = {judge: [tokenise(result[uid, arm]["transcript"])[-1:] == tokenise(row["text"])[-1:]
                         for uid, row in rows.items()] for judge, result in grades.items()}
        joint = [all(flags) for flags in zip(*final.values())]
        decisions[arm] = joint
        scores[arm] = dict(final={judge: sum(flags) for judge, flags in final.items()}, joint_final=sum(joint),
                           exact_sentence={judge: sum(not result[uid, arm]["errors"] for uid in rows)
                                           for judge, result in grades.items()})
    baseline = decisions["generated"]
    for arm, joint in decisions.items():
        scores[arm]["joint_rescued"] = sum(not a and b for a, b in zip(baseline, joint, strict=True))
        scores[arm]["joint_regressed"] = sum(a and not b for a, b in zip(baseline, joint, strict=True))
    save(out / "scores.json", dict(cases=len(rows), results=scores))
    demo = rows["action-04-1-question"]
    order = ("generated", "stock_ending_fixed_duration", "measured_magnitude",
             "predicted_with_stock_phase", "full_renderer_measured_magnitude")
    pause = np.zeros(round(.5 * RATE), dtype=np.int16)
    write(out / "listen-spectral-ceiling.wav", RATE, np.concatenate([
        part for arm in order for part in (pcm(demo["files"][arm]), pause)
    ]))
    save(out / "listening.json", dict(uid=demo["uid"], text=demo["text"], order=order))
    print(scores, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "whisper", "grapheme", "phones", "summarize"))
    parser.add_argument("panel", type=Path)
    parser.add_argument("swap", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.stage == "prepare":
        prepare(args.panel, args.swap, args.out)
    elif args.stage == "summarize":
        summarize(args.out)
    elif args.stage == "phones":
        phone_audit(args.swap, args.out)
    else:
        grade(args.swap, args.out, args.stage)
