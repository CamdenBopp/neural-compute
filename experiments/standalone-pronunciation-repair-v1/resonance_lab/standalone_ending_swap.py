"""Localize sentence-ending errors on the frozen Ava subset using paired word swaps."""
import argparse
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.io.wavfile import write

from media_library import unified_speech_say_timing as timing
from media_library.unified_speech_strategy import capture_reference, load, save
from media_library.unified_speech_word_repair import RATE, time_scale, tokenise
from .final_stop_shape import pcm
from .standalone_context_generalization import SOURCE

BASE = "generated"
ARMS = (BASE, "stock", "stock_ending", "stock_ending_fixed_duration", "generated_ending")
FADE = round(.006 * RATE)


def splice(prefix, tail):
    """Smooth the donor onset while preserving the complete recipient prefix."""
    tail = tail.astype(np.float64, copy=True)
    ramp = .5 - .5 * np.cos(np.linspace(0, np.pi, FADE))
    tail[:FADE] = (1 - ramp) * prefix[-1] + ramp * tail[:FADE]
    return np.concatenate((prefix, np.rint(np.clip(tail, -32768, 32767)).astype(np.int16)))


def prepare(panel, out, stock_archive=None):
    import torch

    source = SOURCE.resolve()
    sys.path.insert(0, str(source))
    module = import_module("synth6000")
    checkpoint = sha256((source / "weights.pt").read_bytes()).hexdigest()
    if checkpoint != load(panel / "protocol.json")["sha256"] or module.rate != RATE:
        raise ValueError("The checkpoint must match the archived Ava panel.")
    model = module.Synth()
    aligner = timing.Aligner()

    selected = [r for r in load(panel / "audio.json") if r["voice_index"] == 1]
    archive = {r["uid"]: r for r in load(panel / "replay-verification.json") if r["arm"] == "full"}
    out.mkdir(parents=True, exist_ok=False)
    if stock_archive is not None:
        frozen_stock = {r["uid"]: r["files"]["stock"] for r in load(stock_archive / "audio.json")}
    rows, receipts = [], []
    for row in selected:
        uid, text = row["uid"], row["text"]
        original_path = Path(row["files"]["full"])
        gen = pcm(original_path)
        if sha256(original_path.read_bytes()).hexdigest() != archive[uid]["sha256"]:
            raise ValueError(f"The archived generated audio changed for {uid}")
        with torch.inference_mode():
            ids, features = module.inputs(text)
            _, duration = model.model(ids, features, torch.full_like(ids[:, 0], row["voice_index"]))
        frames = (duration.clamp(.06, 1.5) * RATE / module.hop).round().int().tolist()
        gen_cut = round((sum(frames[:-1]) - .5) * module.hop)
        if len(gen) != (sum(frames) - 1) * module.hop or not 0 < gen_cut < len(gen) - FADE:
            raise ValueError(f"Can't recover original generated timing for {uid}")

        stock_path = out / f"{uid}-stock.wav"
        if stock_archive is None:
            capture_reference(row, stock_path)
        else:
            stock_path.write_bytes(Path(frozen_stock[uid]).read_bytes())
        stock = pcm(stock_path)
        cuts = aligner.boundaries(stock_path, tokenise(text))
        stock_cut, stock_end = timing.timeline(stock / 32768, cuts)[-1]
        if not 0 < stock_cut < stock_end - FADE or stock_end > len(stock):
            raise ValueError(f"Invalid stock boundary for {uid}")
        gen_head, gen_tail = gen[:gen_cut], gen[gen_cut:]
        stock_head, stock_tail = stock[:stock_cut], stock[stock_cut:]
        scaled_stock = time_scale(stock[stock_cut:stock_end].astype(np.float64), len(gen_tail))

        files = {BASE: str(original_path), "stock": str(stock_path)}
        hybrids = {
            "stock_ending": (gen_head, stock_tail),
            "stock_ending_fixed_duration": (gen_head, scaled_stock),
            "generated_ending": (stock_head, gen_tail),
        }
        for arm, (head, tail) in hybrids.items():
            path = out / f"{uid}-{arm}.wav"
            write(path, RATE, splice(head, tail))
            files[arm] = str(path)
        rows.append(dict(row, files=files))
        receipts.append(dict(uid=uid, generated_cut=gen_cut, stock_cut=stock_cut, stock_end=stock_end,
                             generated_samples=len(gen), stock_samples=len(stock),
                             sha256={arm: sha256(Path(path).read_bytes()).hexdigest()
                                     for arm, path in files.items()}))

    save(out / "audio.json", rows)
    save(out / "receipts.json", receipts)
    save(out / "protocol.json", dict(
        subset="All Ava cases from the existing word-order panel, selected before scoring.",
        cases=len(rows), checkpoint=checkpoint, stock_source=str(stock_archive) if stock_archive else "macOS say",
        macos=subprocess.check_output(["sw_vers", "-buildVersion"], text=True).strip(),
        fade_samples=FADE,
        boundaries="Generated cut uses the model timing. Stock cut uses the existing grapheme forced "
                   "aligner with a local energy refinement. The matched-duration arm stretches the "
                   "active stock ending by WSOLA. Original generated and stock arms are untouched.",
    ))


def grade(out, panel, judge):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows = load(out / "audio.json")
    old = {(r["uid"], r["arm"]): r for r in load(panel / f"{judge}.json")}
    controls = [dict(old[r["uid"], "full"], arm=BASE) for r in rows]
    fresh = [dict(r, files={arm: path for arm, path in r["files"].items() if arm != BASE}) for r in rows]
    if judge == "whisper":
        path = out / "whisper-new.json"
        try:
            whisper_grades(fresh, path, "base.en.pt", "mps")
        except RuntimeError:
            whisper_grades(fresh, path, "base.en.pt", "cpu")
        newer = load(path)
    else:
        newer = recognize_ctc(fresh, batch_exact_lengths=True)
    save(out / f"{judge}.json", controls + newer)


def summarize(out):
    rows = {r["uid"]: r for r in load(out / "audio.json")}
    receipts = {r["uid"]: r for r in load(out / "receipts.json")}
    if set(receipts) != set(rows):
        raise ValueError("Missing splice receipts")
    for uid, row in rows.items():
        info = receipts[uid]
        gen_cut, stock_cut = info["generated_cut"], info["stock_cut"]
        clips = {arm: pcm(row["files"][arm]) for arm in ARMS}
        for arm, path in row["files"].items():
            if sha256(Path(path).read_bytes()).hexdigest() != info["sha256"][arm]:
                raise ValueError(f"Wave file changed for {uid} / {arm}")
        for arm, original, cut in (("stock_ending", BASE, gen_cut),
                                   ("stock_ending_fixed_duration", BASE, gen_cut),
                                   ("generated_ending", "stock", stock_cut)):
            if not np.array_equal(clips[arm][:cut], clips[original][:cut]):
                raise ValueError(f"Prefix changed for {uid} / {arm}")
        if len(clips["stock_ending_fixed_duration"]) != len(clips[BASE]):
            raise ValueError(f"Duration changed for {uid}")
        for arm, donor, cut, donor_cut in (("stock_ending", "stock", gen_cut, stock_cut),
                                           ("generated_ending", BASE, stock_cut, gen_cut)):
            if not np.array_equal(clips[arm][cut + FADE:], clips[donor][donor_cut + FADE:]):
                raise ValueError(f"Donor ending changed for {uid} / {arm}")

    report, final = {}, {}
    for judge in ("whisper", "grapheme"):
        records = load(out / f"{judge}.json")
        grades = {(r["uid"], r["arm"]): r for r in records}
        if len(records) != len(rows) * len(ARMS) or set(grades) != {
            (uid, arm) for uid in rows for arm in ARMS
        }:
            raise ValueError(f"Incomplete {judge}")
        final[judge] = {(uid, arm): tokenise(r["transcript"])[-1:] == tokenise(rows[uid]["text"])[-1:]
                        for (uid, arm), r in grades.items()}
        report[judge] = {}
        for arm in ARMS:
            results = [grades[uid, arm] for uid in rows]
            hits = [final[judge][uid, arm] for uid in rows]
            baseline = [final[judge][uid, BASE] for uid in rows]
            report[judge][arm] = dict(
                final_word=sum(hits), sentence=sum(r["errors"] == 0 for r in results),
                errors=sum(r["errors"] for r in results), words=sum(r["words"] for r in results),
                final_word_rescues=sum(after and not before for before, after in zip(baseline, hits)),
                final_word_regressions=sum(before and not after for before, after in zip(baseline, hits)),
            )
    joint_final = {arm: sum(all(final[judge][uid, arm] for judge in final) for uid in rows) for arm in ARMS}
    save(out / "scores.json", dict(cases=len(rows), judges=report, joint_final=joint_final))
    demo = next((r for uid, r in rows.items() if not final["whisper"][uid, BASE]), next(iter(rows.values())))
    order = (BASE, "stock_ending_fixed_duration", "generated_ending", "stock")
    pause = np.zeros(round(.5 * RATE), dtype=np.int16)
    write(out / "listen-ending-swap.wav", RATE, np.concatenate([
        part for arm in order for part in (pcm(demo["files"][arm]), pause)
    ]))
    save(out / "listening.json", dict(uid=demo["uid"], order=order, text=demo["text"]))
    print(report, joint_final, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "whisper", "grapheme", "summarize"))
    parser.add_argument("panel", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--stock-archive", type=Path)
    args = parser.parse_args()
    if args.stage == "prepare":
        prepare(args.panel, args.out, args.stock_archive)
    elif args.stage == "summarize":
        summarize(args.out)
    else:
        grade(args.out, args.panel, args.stage)
