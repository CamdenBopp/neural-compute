"""Fit voice conditioning on the per-voice say bank and evaluate unseen texts."""
import argparse
import json
from pathlib import Path
import tempfile

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten
import numpy as np

from . import unified_core as core
from . import unified_say_voice as model
from . import unified_v2 as v2

SEED = 761344


def load(path):
    return json.loads(path.read_text())


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def bank(folder, vocabulary, train_voices):
    prompts = {row["id"]: row for row in load(folder / "prompts.json")}
    encoded = {key: core.speech_inputs(row["text"], 1, vocabulary) for key, row in prompts.items()}
    intervals = []
    references = []
    word_ids, cues, spectra, times, speakers = [], [], [], [], []
    total = 0
    for index, record in enumerate(train_voices):
        voice_dir = folder / "voices" / f"{record['index']:03d}"
        with np.load(voice_dir / "features.npz", allow_pickle=False) as arrays:
            native = arrays["spectra"]
            duration = arrays["durations"]
        count = 0
        for sample in load(voice_dir / "samples.json"):
            key = sample["id"]
            ids, flags = encoded[key]
            sl = slice(sample["first_word"], sample["first_word"] + sample["words"])
            assert len(ids) == sample["words"]
            if sample["split"] == "test":
                references.append(dict(voice=index, name=record["name"], id=key, text=prompts[key]["text"],
                                       ids=ids, flags=flags, spectra=native[sl], duration=duration[sl],
                                       teacher=str(voice_dir / (key+".wav"))))
            else:
                word_ids.append(ids)
                cues.append(flags)
                spectra.append(native[sl])
                times.append(np.log(np.maximum(duration[sl], .04)))
                speakers.append(np.full(len(ids), index, dtype=np.int32))
                count += len(ids)
        intervals.append((total, count))
        total += count
    return tuple(np.concatenate(x) for x in (word_ids, cues, speakers, spectra, times)), np.asarray(intervals), references


def acoustic_loss(network, ids, flags, voice, target, expected):
    pred, duration = network.named_speech(ids, flags, voice)
    residual = pred - target
    temporal = residual[:, :, 1:] - residual[:, :, :-1]
    bands = residual[:, 1:, :] - residual[:, :-1, :]
    return (mx.mean(residual**2) + .55 * mx.mean(temporal**2) + .12 * mx.mean(bands**2)
            + .22 * mx.mean((duration - expected)**2))


def evaluate(main, original, refs, voices, vocabulary, out):
    summary = {}
    rows = []
    rendered = set()
    for item in refs:
        name, index = item["name"], item["voice"]
        ids, flags = mx.array(item["ids"]), mx.array(item["flags"])
        voice = mx.full((len(ids),), index, dtype=mx.int32)
        wrong = mx.full((len(ids),), (index + max(1, len(voices)//2)) % len(voices), dtype=mx.int32)
        expected = core.interpolate(item["spectra"], core.SPEECH_FRAMES)
        spectrum, duration = main.named_speech(ids, flags, voice)
        wrong_spectra, _ = main.named_speech(ids, flags, wrong)
        standard = original("speech", (ids, flags))[:, :-1].reshape(expected.shape)
        def rmse(target):
            return float(np.sqrt(np.mean((np.array(target) - expected)**2)))
        row = dict(voice=index, name=name, id=item["id"], text=item["text"], teacher=item["teacher"],
                   matched_rmse=rmse(spectrum), wrong_voice_rmse=rmse(wrong_spectra), common_voice_rmse=rmse(standard),
                   word_duration_mae=float(np.mean(abs(np.exp(np.clip(np.array(duration), -3, 1)) - item["duration"]))))
        if index not in rendered:
            rendered.add(index)
            path = out / "examples" / f"{index:03d}.wav"
            model.emit(main, item["text"], vocabulary, index, path)
            row["generated"] = str(path)
        rows.append(row)
    metrics = ("matched_rmse", "wrong_voice_rmse", "common_voice_rmse", "word_duration_mae")
    for i, voice in enumerate(voices):
        group = [x for x in rows if x["voice"] == i]
        if group:
            summary[voice["name"]] = dict(test=len(group), **{key: float(np.mean([r[key] for r in group]))
                                                            for key in metrics})
    dump(out/"heldout-rows.json", rows)
    dump(out/"by-voice.json", summary)
    return dict(voices_scored=len(summary), test_sentences=len(rows),
                **{key: float(np.mean([s[key] for s in summary.values()])) for key in metrics},
                better_than_common=sum(s["matched_rmse"] < s["common_voice_rmse"] for s in summary.values()),
                better_than_wrong_voice=sum(s["matched_rmse"] < s["wrong_voice_rmse"] for s in summary.values()))


def train(checkpoint, folder, steps):
    out = Path(tempfile.mkdtemp(prefix="say-voices-", dir=checkpoint.parent.parent))
    (out/"examples").mkdir()
    print("Run directory", out, flush=True)
    vocabulary = load(checkpoint.parent/"vocabulary.json")
    stats = load(folder/"collection.json")
    inventory = load(folder/"inventory.json")
    if len(stats) != len(inventory["voices"]):
        raise RuntimeError("Complete the installed voice inventory before fitting")
    exclusions = folder / "excluded-voices.json"
    excluded = load(exclusions) if exclusions.is_file() else {}
    voices = [row for row in stats if row["name"] not in excluded and not row.get("excluded")
              and row["train"] >= 16 and row["test"] >= 1]
    dump(out / "exclusions.json", excluded)
    if len(voices) < 2:
        raise RuntimeError("Insufficient usable voices")
    dump(out/"voices.json", [{key: row[key] for key in ("name", "locale", "index", "train", "test")} for row in voices])
    dump(out/"vocabulary.json", vocabulary)
    dump(out/"protocol.json", dict(initial=str(checkpoint), data=str(folder), steps=steps, seed=SEED,
         samples_requested_per_voice=300, sampled_voice_probability="uniform", updates="only new named-voice adapter",
         evaluation="six unseen prompts per voice, exact same known words at held-out inference",
         references="say compact PCM-derived spectra; DTW word timing is approximate",
         baseline="same unadapted shared voice or a mismatched voice condition"))
    arrays, limits, reference = bank(folder, vocabulary, voices)
    print(len(voices), "training voices", len(arrays[0]), "aligned training words", len(reference), "held-out sentences", flush=True)
    mx.random.seed(SEED)
    rng = np.random.default_rng(SEED)
    whole = model.SayVoice(len(vocabulary), len(voices))
    whole.load_weights(str(checkpoint), strict=False)
    original = v2.UnifiedV2(len(vocabulary))
    original.load_weights(str(checkpoint))
    whole.freeze()
    whole.voice_adapter.unfreeze()
    grad = nn.value_and_grad(whole, acoustic_loss)
    opt = optim.Adam(.001)
    for step in range(1, steps+1):
        selected = rng.integers(len(voices), size=128)
        first, count = limits[selected].T
        indices = first + (rng.random(len(selected)) * count).astype(int)
        inputs = [mx.array(x[indices]) for x in arrays[:3]]
        target = mx.array(core.interpolate(arrays[3][indices], core.SPEECH_FRAMES).astype(np.float32))
        lengths = mx.array(arrays[4][indices], dtype=mx.float32)
        score, g = grad(whole, *inputs, target, lengths)
        opt.update(whole, g)
        mx.eval(whole.trainable_parameters(), opt.state, score)
        if step == steps * 3 // 5:
            opt.learning_rate = .0004
        if step % 400 == 0 or step == steps:
            whole.save_weights(str(out/"unified-say.safetensors"))
            row = dict(step=step, loss=score.item())
            with (out/"training.jsonl").open("a") as log:
                log.write(json.dumps(row)+"\n")
            print(row, flush=True)

    new = dict(tree_flatten(whole.parameters()))
    assert all(bool(mx.array_equal(p, new[k]).item()) for k, p in tree_flatten(original.parameters()))
    summary = evaluate(whole, original, reference, voices, vocabulary, out)
    summary.update(training_voices=len(voices), training_words=len(arrays[0]),
        training_sentences=sum(row["train"] for row in voices), voices_attempted=len(stats),
        other_parameters_unchanged=True)
    dump(out/"summary.json", summary)
    print(summary, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint", type=Path)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--steps", type=int, default=3200)
    args = cli.parse_args()
    train(args.checkpoint,args.folder,args.steps)
