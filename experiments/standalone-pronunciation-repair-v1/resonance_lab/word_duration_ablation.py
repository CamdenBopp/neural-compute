"""Hold the carrier and acoustic controls fixed while varying target-word duration."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import audio, load, save
from .word_boundary_swap import join

GAP_MS = 50
BASE = "generated_generated_50"
STOCK = "generated_stock_50"
ARMS = (BASE, "renderer_150pct", "renderer_stock_duration", "wsola_stock_duration", STOCK)


def render(swap, clock, out):
    from .phone_contrast import synthesize
    from .phone_text import PhoneText, ROOT
    from .vot_text import PAIRS

    extra = {
        word: [phone, *tail]
        for p, b, tail, _ in PAIRS
        for word, phone in ((p, "p"), (b, "b"))
        if word != "pack"
    }
    model = PhoneText(ROOT / "prospective-clock-1", extra)
    clock_rows = {r["uid"]: r for r in load(clock / "generated-boundaries.json")}
    boundaries = {r["uid"]: r for r in load(swap / "boundaries.json")}
    output, measurements = [], []
    out.mkdir(parents=True, exist_ok=False)
    for row in load(swap / "audio.json"):
        uid = row["uid"]
        voice = row["voice_index"]
        ordinal = 100 * row["pair_id"] + voice
        from_sample, to_sample = clock_rows[uid]["target"]
        stock_length = boundaries[uid]["target_samples"]["stock"]
        signal = audio(clock_rows[uid]["source"])
        carrier, target = signal[:from_sample], signal[from_sample:to_sample]
        generated, intervals = model.render(row, ordinal, "phone-targeted")
        if list(intervals[-1]) != [from_sample, to_sample]:
            raise ValueError(f"Clock does not match the frozen timing for {uid}")
        controls = model.acoustic_tracks(repair.tokenise(row["text"]), voice, "phone-targeted")

        def render_target(length):
            end = from_sample + length
            spec = dict(row, intervals=[*intervals[:-1], (from_sample, end)], samples=end)
            return synthesize(model, spec, *controls, ordinal)

        if not np.array_equal(render_target(len(target)), generated):
            raise ValueError(f"Duration intervention cannot reproduce synthesis for {uid}")
        expected_pcm = np.rint(np.clip(join(carrier, target, GAP_MS), -1, 1) * 32767)
        if not np.array_equal(expected_pcm, audio(row["files"][BASE]) * 32768):
            raise ValueError(f"Baseline splice does not match for {uid}")
        fixed_length = round(1.5 * len(target))
        candidates = {
            "renderer_150pct": render_target(fixed_length)[from_sample:],
            "renderer_stock_duration": render_target(stock_length)[from_sample:],
            "wsola_stock_duration": repair.time_scale(target, stock_length),
        }
        files = {arm: row["files"][arm] for arm in (BASE, STOCK)}
        for arm, candidate in candidates.items():
            path = out / f"{uid}-{arm}.wav"
            repair.emit(path, join(carrier, candidate, GAP_MS))
            files[arm] = str(path)
        output.append(dict(row, files={arm: files[arm] for arm in ARMS}))
        measurements.append(dict(uid=uid, **{BASE: len(target), STOCK: stock_length},
                                 **{arm: len(candidate) for arm, candidate in candidates.items()}))
    save(out / "audio.json", output)
    save(out / "durations.json", measurements)
    save(out / "protocol.json", dict(
        cases=len(output), carrier="frozen generated", inserted_gap_ms=GAP_MS,
        controls="The renderer arms hold predicted acoustic control tracks and seed fixed. "
                 "Only the last word's scheduled sample count changes. WSOLA stretches the archived waveform. "
                 "All arms use the same level matching and splice fades.",
        stock_oracle="Stock durations are supplied offline to two generated test arms.",
    ))


def grade(out, *, batch_exact_lengths=False):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from .stop_cue_transfer import grade as grade_whisper

    grade_whisper(out)
    save(out / "wav2vec2.json", recognize_ctc(load(out / "audio.json"),
                                              batch_exact_lengths=batch_exact_lengths))


def summarize(out, forced):
    from media_library.unified_say_diagnostic_asr import tokens

    rows = {r["uid"]: r for r in load(out / "audio.json")}
    summary = {}
    exact = {}
    paired = {}
    for judge, path in (("whisper_open", out / "whisper.json"),
                        ("wav2vec2_open", out / "wav2vec2.json"),
                        ("wav2vec2_forced", forced / "grades.json")):
        raw = {(r["uid"], r["arm"]): r for r in load(path)}
        if set(raw) != {(uid, arm) for uid in rows for arm in ARMS}:
            raise ValueError(f"Incomplete or mismatched cohort for {judge}")
        passed = {}
        for (uid, arm), result in raw.items():
            passed[uid, arm] = (result["margin"] > 0 if judge == "wav2vec2_forced"
                                else tokens(result["transcript"])[-1:] == [rows[uid]["word"]])
        summary[judge] = {arm: sum(passed[uid, arm] for uid in rows) for arm in ARMS}
        if judge != "wav2vec2_forced":
            exact[judge] = {arm: sum(raw[uid, arm]["errors"] == 0 for uid in rows) for arm in ARMS}
        paired[judge] = {
            arm: dict(
                rescues=sum(not passed[uid, BASE] and passed[uid, arm] for uid in rows),
                regressions=sum(passed[uid, BASE] and not passed[uid, arm] for uid in rows),
            )
            for arm in ARMS[1:]
        }
    duration_rows = load(out / "durations.json")
    durations = {
        arm: float(np.median([r[arm] for r in duration_rows]) * 1000 / repair.RATE)
        for arm in ARMS
    }
    example = next(iter(rows.values()))
    pause = np.zeros(round(.4 * repair.RATE))
    repair.emit(out / "listen-duration.wav",
                np.concatenate([part for arm in ARMS for part in (audio(example["files"][arm]), pause)]))
    save(out / "listening.json", dict(uid=example["uid"], text=example["text"], order=ARMS))
    scores = dict(cases=len(rows), target_correct=summary, exact_sentence=exact,
                  paired_vs_baseline=paired, median_word_ms=durations)
    save(out / "scores.json", scores)
    print(scores, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="stage", required=True)
    render_parser = commands.add_parser("render")
    for argument in ("swap", "clock", "out"):
        render_parser.add_argument(argument, type=Path)
    commands.add_parser("grade").add_argument("out", type=Path)
    summary = commands.add_parser("summarize")
    summary.add_argument("out", type=Path)
    summary.add_argument("forced", type=Path)
    args = parser.parse_args()
    if args.stage == "render":
        render(args.swap, args.clock, args.out)
    elif args.stage == "grade":
        grade(args.out)
    else:
        summarize(args.out, args.forced)
