"""Test internal phone boundaries independently of target-word duration."""
import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter, resample_poly, sosfiltfilt

from media_library.unified_speech_strategy import audio, load, save
from media_library.unified_speech_word_repair import RATE, emit, tokenise
from .word_boundary_swap import join
from .word_duration_ablation import GAP_MS, grade

PREDICTED = "renderer_stock_duration"
STOCK = "generated_stock_50"
ARMS = (PREDICTED, "equal_phone_slots", "espeak_text_slots", "espeak_dtw_slots", "phonetic_ctc_slots", STOCK)


def forced_path(logits, target, blank):
    """Viterbi alignment over the interleaved label/blank CTC states."""
    labels = np.full(2 * len(target) + 1, blank, dtype=int)
    labels[1::2] = target
    n, states = len(logits), len(labels)
    costs = np.full((n, states), -np.inf)
    parents = np.full((n, states), -1, dtype=int)
    costs[0, :2] = logits[0, labels[:2]]
    for time in range(1, n):
        for state in range(states):
            previous = [state]
            if state:
                previous.append(state - 1)
            if state >= 2 and labels[state] != blank and labels[state] != labels[state - 2]:
                previous.append(state - 2)
            best = max(previous, key=lambda prior: costs[time - 1, prior])
            costs[time, state] = costs[time - 1, best] + logits[time, labels[state]]
            parents[time, state] = best
    last = max((states - 2, states - 1), key=lambda state: costs[-1, state])
    if not np.isfinite(costs[-1, last]):
        raise ValueError("The emission frames cannot align the full target sequence")
    alignment = [last]
    for time in range(n - 1, 0, -1):
        alignment.append(parents[time, alignment[-1]])
    return np.asarray(alignment[::-1])


def native_clips(anchors, bounds):
    source = {r["uid"]: r for r in load(anchors / "audio.json")}
    for row in load(bounds / "boundaries.json"):
        uid = row["uid"]
        start, stop = row["stock_intervals"][-1]
        clip = audio(source[uid]["files"]["stock"])[start:stop]
        yield uid, source[uid]["word"], clip


def phonetic(anchors, bounds, out):
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2ForCTC

    from .donor_phone_audit import pronunciations
    from .phone_feedback_score import MODEL, REVISION

    torch.set_num_threads(3)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    feature = Wav2Vec2FeatureExtractor.from_pretrained(MODEL, revision=REVISION, local_files_only=True)
    model = Wav2Vec2ForCTC.from_pretrained(MODEL, revision=REVISION, local_files_only=True).eval().to(device)
    codes = load(Path(hf_hub_download(MODEL, "vocab.json", revision=REVISION, local_files_only=True)))
    clips = list(native_clips(anchors, bounds))
    expected = pronunciations(sorted({word for _, word, _ in clips}), codes)
    receptive, stride = 1, 1
    for width, factor in zip(model.config.conv_kernel, model.config.conv_stride, strict=True):
        receptive += (width - 1) * stride
        stride *= factor
    pad = 960
    result = []
    with torch.inference_mode():
        for uid, word, clip in clips:
            waveform = np.pad(resample_poly(clip.astype(np.float32), 640, 441), pad)
            batch = feature(waveform, sampling_rate=16000, return_tensors="pt")
            logits = model(**{k: v.to(device) for k, v in batch.items()}).logits.cpu()[0].log_softmax(-1)
            phones = expected[word]
            route = forced_path(logits.numpy(), [codes[p] for p in phones], model.config.pad_token_id)
            centers = (np.arange(len(route)) * stride + (receptive - 1) / 2 - pad) / 16000
            supports = [centers[route == i] for i in range(1, 2 * len(phones), 2)]
            edges = [(a[-1] + b[0]) / 2 for a, b in zip(supports[:-1], supports[1:], strict=True)]
            seconds = len(clip) / RATE
            result.append(dict(uid=uid, word=word, ipa=phones,
                               internal_fractions=(np.array(edges) / seconds).tolist(),
                               emission_step_seconds=stride / 16000))
    save(out, result)


def render(duration, anchors, bounds, ctc, out, library):
    from .phone_contrast import synthesize
    from .phone_text import PhoneText, ROOT
    from .teacher_boundaries import ordered_edges, prior_edges, teacher_donors, transferred_edges
    from .vot_text import PAIRS
    from .word_production import FRAMES, frame_features

    extra = {word: [phone, *tail] for p, b, tail, _ in PAIRS
             for word, phone in ((p, "p"), (b, "b")) if word != "pack"}
    engine = PhoneText(ROOT / "prospective-clock-1", extra)
    rows = load(duration / "audio.json")
    lexicon = {row["word"]: engine.lexicon[row["word"]] for row in rows}
    donors, rejected = teacher_donors(library, lexicon, set())
    if rejected:
        raise ValueError(f"Clock donor pronunciation mismatch: {rejected}")
    native = {uid: signal for uid, _, signal in native_clips(anchors, bounds)}
    alignments = {r["uid"]: r for r in load(ctc)}
    out.mkdir(parents=True, exist_ok=False)
    results, receipts = [], []
    for row in rows:
        uid, word, voice = row["uid"], row["word"], row["voice_index"]
        ordinal = 100 * row["pair_id"] + voice
        words = tokenise(row["text"])
        _, intervals = engine.render(row, ordinal, "phone-targeted")
        start = intervals[-1][0]
        stop = start + len(native[uid])
        spec = dict(row, intervals=[*intervals[:-1], (start, stop)], samples=stop)
        fixed = audio(row["files"][PREDICTED])
        prefix = fixed[:start + round(GAP_MS * RATE / 1000)]
        phone_count = len(lexicon[word])
        traced = alignments[uid]
        if len(traced["ipa"]) != phone_count:
            raise ValueError(f"CTC and renderer phone inventories differ for {word}")
        candidates = {
            PREDICTED: prior_edges(lexicon[word], engine.prior),
            "equal_phone_slots": ordered_edges(np.rint(np.linspace(0, FRAMES, phone_count + 1))),
            "espeak_text_slots": donors[word][1],
            "espeak_dtw_slots": transferred_edges(donors[word], frame_features(native[uid])),
            "phonetic_ctc_slots": ordered_edges(np.r_[0, np.rint(FRAMES * np.array(traced["internal_fractions"])), FRAMES]),
        }
        files = {arm: row["files"][arm] for arm in (PREDICTED, STOCK)}
        for arm, edges in candidates.items():
            tracks = engine.acoustic_tracks(words, voice, "phone-targeted", phone_edges={word: edges})
            target = synthesize(engine, spec, *tracks, ordinal)[start:]
            carrier = audio(row["files"][PREDICTED])[:start]
            # Join uses its existing fade and leveling. Preserve the archived carrier prefix exactly.
            splice = join(carrier, target, GAP_MS)
            quantized = np.rint(np.clip(splice[len(prefix):], -1, 1) * 32767)
            if arm == PREDICTED:
                if not np.array_equal(quantized, fixed[len(prefix):] * 32768):
                    raise ValueError(f"Baseline target PCM differs for {uid}")
                continue
            path = out / f"{uid}-{arm}.wav"
            write(path, RATE, np.r_[np.rint(prefix * 32768), quantized].astype("<i2"))
            files[arm] = str(path)
        results.append(dict(row, files={arm: files[arm] for arm in ARMS}))
        receipts.append(dict(uid=uid, word=word, phones=lexicon[word], fixed_target_samples=len(native[uid]),
                             frame_edges={arm: edges.tolist() for arm, edges in candidates.items()}))
    save(out / "audio.json", results)
    save(out / "edges.json", receipts)
    save(out / "protocol.json", dict(
        cases=len(results), control_frames=FRAMES,
        fixed="Generated carrier, 50 ms pause, target duration, decoder weights, random seed and renderer. "
              "Only text-controller phone boundaries change; all acoustic controls remain generated.",
        clocks="Prior, equal slots, eSpeak-only slots, eSpeak-to-stock spectral DTW, and forced CTC on stock.",
        limits="The two recording-aligned clocks are approximate oracle inputs, not inference-time text clocks.",
    ))


def final_k_diagnostic(rows, edges, out):
    band = butter(4, (2200, 4900), btype="bandpass", fs=RATE, output="sos")
    window = round(.008 * RATE)
    details = []
    for info in edges:
        if info["phones"][-1] != "k":
            continue
        uid = info["uid"]
        for arm, path in rows[uid]["files"].items():
            target = audio(path)[-info["fixed_target_samples"]:]
            mean_energy = np.mean(target**2)
            high = sosfiltfilt(band, target)[-round(.09 * RATE):]
            peak = np.lib.stride_tricks.sliding_window_view(high**2, window).mean(axis=1).max()
            details.append(dict(
                uid=uid, word=info["word"], arm=arm,
                last_30ms_energy_db_relative_to_word=float(10 * np.log10(
                    max(np.mean(target[-round(.03 * RATE):]**2) / mean_energy, 1e-12)
                )),
                tail_peak_highband_db_relative_to_word=float(10 * np.log10(max(peak / mean_energy, 1e-12))),
            ))
    metrics = ("last_30ms_energy_db_relative_to_word", "tail_peak_highband_db_relative_to_word")
    medians = {
        arm: {key: float(np.median([r[key] for r in details if r["arm"] == arm])) for key in metrics}
        for arm in ARMS
    }
    save(out / "final-k-diagnostic.json", dict(
        cases=len(details) // len(ARMS), median=medians, per_clip=details,
        method="2.2–4.9 kHz filter and peak 8 ms energy within the final 90 ms. "
               "The metric measures late energy, not the identity of a consonant.",
    ))


def summarize(out):
    from media_library.unified_say_diagnostic_asr import tokens

    rows = {r["uid"]: r for r in load(out / "audio.json")}
    report, passed = {}, {}
    for label in ("whisper", "wav2vec2"):
        grades = {(r["uid"], r["arm"]): r for r in load(out / f"{label}.json")}
        if set(grades) != {(uid, arm) for uid in rows for arm in ARMS}:
            raise ValueError(f"Missing grades for {label}")
        passed[label] = {
            (uid, arm): tokens(r["transcript"])[-1:] == [rows[uid]["word"]]
            for (uid, arm), r in grades.items()
        }
        report[label] = {arm: sum(passed[label][uid, arm] for uid in rows) for arm in ARMS}
    both = {arm: sum(all(r[uid, arm] for r in passed.values()) for uid in rows) for arm in ARMS}
    edge_rows = load(out / "edges.json")
    final_k_diagnostic(rows, edge_rows, out)
    clock_change = {}
    for arm in ARMS[1:-1]:
        deltas = [np.mean(abs(np.array(r["frame_edges"][arm][1:-1]) - r["frame_edges"][PREDICTED][1:-1]))
                  for r in edge_rows]
        clock_change[arm] = float(np.median(deltas))
    save(out / "scores.json", dict(cases=len(rows), targets=report, both_open=both,
                                  median_internal_shift_frames=clock_change))
    first = next(iter(rows.values()))
    pause = np.zeros(round(.4 * RATE))
    emit(out / "listen-phone-clocks.wav",
         np.concatenate([part for arm in ARMS for part in (audio(first["files"][arm]), pause)]))
    save(out / "listening.json", dict(uid=first["uid"], text=first["text"], order=ARMS))
    print(report, both, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="stage", required=True)
    for stage, keys in (
        ("align", ("anchors", "bounds", "out")),
        ("render", ("duration", "anchors", "bounds", "ctc", "out", "library")),
        ("grade", ("out",)),
        ("summarize", ("out",)),
    ):
        command = stages.add_parser(stage)
        for key in keys:
            command.add_argument(key, type=Path)
    args = parser.parse_args()
    if args.stage == "align":
        phonetic(args.anchors, args.bounds, args.out)
    elif args.stage == "render":
        render(args.duration, args.anchors, args.bounds, args.ctc, args.out, args.library)
    elif args.stage == "grade":
        grade(args.out)
    else:
        summarize(args.out)
