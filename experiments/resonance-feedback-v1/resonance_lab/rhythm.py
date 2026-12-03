"""Compare fixed and learned comma timing on matched lexical pairs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import audio, capture_reference, load, save
from .prosody_plan import VOICES

# Hold out every wording in the final eight pairs.
PROMPTS = (
    ("We will pack the book", "then we can walk to the shop"),
    ("Near the lake", "we can see the blue chair"),
    ("She can hear the song", "though she will stop"),
    ("From the yard", "he can see the green gate"),
    ("You can keep the cup", "then we can move the chair"),
    ("Near the road", "they will put the red book"),
    ("They will get the key", "then he can move the map"),
    ("From the shop", "you can walk to the tree"),
    ("He can hear the voice", "though they will run"),
    ("Near the tree", "she can see the pink shirt"),
    ("She will read the name", "then he can get the coat"),
    ("From the wall", "we can hear that song"),
    ("We will get the pink chair", "then we will move the map"),
    ("Near the gate", "they can keep the blue coat"),
    ("They can see the green road", "though we will turn"),
    ("From the farm", "she can hear the voice"),
    ("They will pack the red shirt", "then they can put the book near the wall"),
    ("Near the shop", "he can see the red chair"),
    ("We can hear the song", "though you will walk to the lake"),
    ("From the road", "they can see the pink chair"),
    ("He will get the cup", "then she can keep the blue book"),
    ("Near the farm", "you can see the red gate"),
    ("You can keep the green coat", "though he can choose the pink shirt"),
    ("From the lake", "we can walk to the yard"),
)


def prepare(out):
    _, voices = repair.inventory()
    lexicon = load(Path("artifacts/unified-model/context-factorial-data/phonemes.json"))
    rows = []
    for family, (left, right) in enumerate(PROMPTS):
        words = repair.tokenise(f"{left} {right}")
        if missing := set(words) - set(lexicon):
            raise ValueError(f"Unknown words in family {family}: {sorted(missing)}")
        for voice in VOICES:
            for mode in ("plain", "comma"):
                text = left + (", " if mode == "comma" else " ") + right + "."
                rows.append(dict(uid=f"{family:02d}-{voice:03d}-{mode}", family=family,
                                 mark=len(repair.tokenise(left))-1, voice_index=voice,
                                 voice=voices[voice]["name"], text=text, mode=mode,
                                 split="train" if family < 16 else "test",
                                 lead_in=right.split()[0] not in ("then", "though")))
    out.mkdir(parents=True, exist_ok=False)
    save(out / "prompts.json", rows)

    def capture(row):
        path = out / f"{row['uid']}.wav"
        capture_reference(row, path)
        return path

    with ThreadPoolExecutor(max_workers=4) as pool:
        paths = list(pool.map(capture, rows))
    aligner = timing.Aligner()
    for i, (row, path) in enumerate(zip(rows, paths, strict=True), 1):
        boundaries = aligner.boundaries(path, repair.tokenise(row["text"]))
        row.update(reference=str(path), intervals=timing.timeline(audio(path), boundaries))
        if i % 24 == 0:
            print(f"Aligned {i}/{len(rows)}", flush=True)
    save(out / "references.json", rows)


def align_measure(intervals, index):
    start, end = intervals[index]
    return (intervals[index+1][0] - end) / repair.RATE, (end - start) / repair.RATE


def taper_gap(wave, intervals, index):
    """Measure consecutive quiet milliseconds centered on the scheduled junction."""
    _, end = intervals[index]
    center = (end + intervals[index+1][0]) // 2
    radius = round(.23 * repair.RATE)
    start = max(0, center-radius)
    window = wave[start:center+radius]
    width = round(.008 * repair.RATE)
    hop = round(.002 * repair.RATE)
    frames = np.lib.stride_tricks.sliding_window_view(window, width)
    rms = np.sqrt(np.mean(frames[::hop] ** 2, axis=1))
    quiet = rms < .004
    middle = round((center-start-width/2)/hop)
    if not quiet[middle]:
        return 0.
    edges = np.flatnonzero(~quiet)
    left = edges[edges < middle]
    right = edges[edges > middle]
    return hop / repair.RATE * ((right[0] if len(right) else len(quiet)) - (left[-1]+1 if len(left) else 0))


def features(row):
    return [1, int(row["voice_index"] == VOICES[1]), int(row["lead_in"])]


def pairs(rows):
    groups = {}
    for row in rows:
        groups.setdefault((row["family"], row["voice_index"]), {})[row["mode"]] = row
    return [(pair["plain"], pair["comma"]) for pair in groups.values()]


def target(plain, comma):
    index = plain["mark"]
    pgap, pduration = align_measure(plain["intervals"], index)
    cgap, cduration = align_measure(comma["intervals"], index)
    return np.array([cgap - pgap, np.log(cduration / pduration)])


def schedule(intervals, index, gap, length):
    result = []
    start = 0
    for i, (a, b) in enumerate(intervals):
        end = start + (round((b-a)*length) if i == index else b-a)
        result.append((start, end))
        start = end + (round(gap * repair.RATE) if i == index else 0)
    return result


def run(plan, out):
    from .phone_contrast import synthesize
    from .phone_text import PhoneText, ROOT

    references = load(plan / "references.json")
    train = pairs([row for row in references if row["split"] == "train"])
    x = np.array([features(plain) for plain, _ in train])
    y = np.array([target(plain, comma) for plain, comma in train])
    beta = np.linalg.solve(x.T @ x + np.diag([0, 1, 1]), x.T @ y)
    by_voice = {voice: np.mean(y[x[:, 1] == i], axis=0) for i, voice in enumerate(VOICES)}
    out.mkdir(parents=True, exist_ok=False)
    save(out / "fit.json", dict(training_pairs=len(train), coefficients=beta.tolist(),
                              voice_mean={v: p.tolist() for v, p in by_voice.items()},
                              feature_order=["intercept", "second voice", "introductory phrase"],
                              target_order=["signed gap change in seconds", "log length ratio"],
                              fitted_from_test=False))
    engine = PhoneText(ROOT / "prospective-clock-1", {})
    measurements = []
    scored = []
    for ordinal, (plain, comma) in enumerate(pairs([r for r in references if r["split"] == "test"])):
        index = plain["mark"]
        voice = plain["voice_index"]
        wave, spans = engine.render(plain, ordinal, "phone-targeted")
        tracks = engine.acoustic_tracks(repair.tokenise(plain["text"]), voice, "phone-targeted")
        predictions = dict(fixed=(.09, np.log(1.15)), calibrated=by_voice[voice],
                           contextual=np.array(features(plain)) @ beta)
        files = {}
        native = target(plain, comma)
        initial_quiet = taper_gap(wave, spans, index)
        baseline_gap, baseline_length = align_measure(spans, index)
        values = {"plain": dict(gap_ms=0., quiet_ms=0., log_length_ratio=0.)}
        sounds = {"plain": wave}
        for arm, (gap, length) in predictions.items():
            updated = schedule(spans, index, np.clip(gap, 0, .25), np.clip(np.exp(length), .85, 1.6))
            spec = dict(comma, samples=updated[-1][-1], intervals=updated)
            sounds[arm] = synthesize(engine, spec, *tracks, ordinal)
            new_gap, new_length = align_measure(updated, index)
            values[arm] = dict(gap_ms=(new_gap-baseline_gap)*1000,
                               quiet_ms=(taper_gap(sounds[arm], updated, index)-initial_quiet)*1000,
                               log_length_ratio=np.log(new_length/baseline_length))
        for arm, signal in sounds.items():
            path = out / f"{plain['uid']}-{arm}.wav"
            repair.emit(path, signal)
            files[arm] = str(path)
        reference_quiet = (taper_gap(audio(comma["reference"]), comma["intervals"], index)
                           - taper_gap(audio(plain["reference"]), plain["intervals"], index))
        measurements.append(dict(uid=plain["uid"], voice=plain["voice"], lead_in=plain["lead_in"],
                                 boundary_after_word=index+1, native=dict(gap_ms=native[0]*1000,
                                 quiet_ms=reference_quiet*1000, log_length_ratio=native[1]), systems=values))
        files.update(native_plain=plain["reference"], native_comma=comma["reference"])
        scored.append(dict(plain, files=files, group="comma-held"))
        if ordinal == 0:
            separator = np.zeros(round(.32*repair.RATE))
            sequence = [wave, sounds["calibrated"], sounds["contextual"]]
            repair.emit(out / "listen-plain-calibrated-contextual.wav",
                        np.concatenate([part for signal in sequence for part in (signal, separator)]))
    save(out / "measurements.json", measurements)
    recognition = out / "recognition"
    recognition.mkdir()
    save(recognition / "audio.json", scored)
    keys = ("gap_ms", "quiet_ms", "log_length_ratio")
    save(out / "scores.json", dict(held_pairs=len(measurements),
         native_median={k: float(np.median([m["native"][k] for m in measurements])) for k in keys},
         native_positive={k: sum(float(m["native"][k]) > 0 for m in measurements) for k in keys},
         median_absolute_error={arm: {
             k: float(np.median([abs(m["systems"][arm][k]-m["native"][k]) for m in measurements]))
             for k in keys} for arm in measurements[0]["systems"]},
         runtime_tts_calls=0, reference_used_by_renderer=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args()
    if args.render:
        run(args.plan, args.render)
    else:
        prepare(args.plan)
