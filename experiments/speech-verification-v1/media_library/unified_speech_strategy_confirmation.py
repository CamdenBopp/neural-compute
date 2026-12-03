"""Evaluate the fast speech renderer on fresh text and train with both length ranges."""
import argparse
from pathlib import Path
import re

import numpy as np

from . import unified_speech_strategy as pilot

TRAIN = (
    "She can hear the voice from the shop near the lake.",
    "Will you put the red coat near the tree then read the book?",
    "Can he get the map from the yard near the farm?",
    "They will pack the green cup then walk to the shop.",
    "You can keep the name though we will choose the song.",
    "Did she get the shirt from the chair near the wall?",
    "We can put the pink cup with the book then turn near the gate.",
    "Will they stop near the lake then turn near the farm?",
    "She will move the blue chair near the wall then read the book.",
    "Did he choose the song though she can hear the joke?",
    "Put the red key with the map then walk near the tree.",
    "They can see the green coat though the road will turn near the farm.",
    "What did you put near the gate with the red cup?",
    "Can you see him walk to the shop near the lake?",
    "We can keep the blue book though she will move the chair.",
    "Did we hear them say the name near the gate?",
    "Read the name then put the book with the map near the wall.",
    "Will you move the pink chair near the tree though he can see you?",
    "We will run from the yard then walk near the farm.",
    "He can choose the red coat then pack the green shirt near the chair.",
    "Did they see the cup near the book with the map?",
    "She can put the green key near the chair then turn to the gate.",
    "Hear the song then read the book.",
    "Can she walk near the lake?",
)

HELDOUT = (
    "We will pack the green coat, then walk near the lake.",
    "Did you hear them run from the shop to the farm?",
    "What did she read near the tree with the blue book?",
    "She can turn near the gate, though he will keep the map.",
    "Put the red book with the pink shirt, then read the name.",
    "Can you get the cup from the chair near the pink wall?",
    "They will see the blue coat though we put the red shirt near the gate.",
    "We can get the key near the tree, then turn to the road.",
    "He will read the name though they can hear the song near the wall.",
    "Will you stop near the farm then walk to the yard with the map?",
    "Choose the red shirt, pack the blue cup, then turn near the lake.",
    "Did she put the map with the book near the shop gate?",
    "Can they hear the name?",
    "She will pack the key.",
    "Move the pink cup.",
    "Read the blue book.",
)


def words(text):
    return tuple(re.findall("[a-z]+", text.lower()))


def prepare(out, prior):
    old = pilot.load(prior / "protocol.json")
    checkpoint = Path(old["checkpoint"])
    vocab, voices, network = pilot.speech_model(checkpoint)
    old_rows = [r for split in ("train", "heldout") for r in pilot.load(prior / split / "cases.json")]
    sources = (pilot.ROOT / "say-voice-bank-1" / "prompts.json",
               Path("artifacts/source_filter/six-thousand/manifest.json"),
               pilot.ROOT / "standalone-teacher-data" / "teacher-training.json")
    known = {words(r["text"]) for r in old_rows}
    for source in sources:
        known.update(words(r["text"]) for r in pilot.load(source))
    wanted = [words(text) for text in (*TRAIN, *HELDOUT)]
    missing = sorted(set(word for seq in wanted for word in seq) - set(vocab))
    assert not missing, missing
    assert len(set(wanted)) == len(wanted)
    collision = set(wanted) & known
    assert not collision, collision
    assert tuple(old["strategies"]) == pilot.STRATEGIES
    out.mkdir(parents=True, exist_ok=False)
    protocol = dict(old, prior=str(prior), training_sentences=len(TRAIN), heldout_sentences=2*len(HELDOUT),
                    fresh_training_distinct=len(TRAIN), fresh_test_distinct=len(HELDOUT),
                    fresh_text_sources_checked=[str(p) for p in sources],
                    length_balance=[.5, .5], frozen_checkpoint=True, promotion="Keep original default; report fixed and policy results separately.")
    pilot.save(out / "protocol.json", protocol)
    group = sorted({r["voice_index"] for r in old_rows})
    assert len(group) == 8
    for name, prompts in (("train", TRAIN), ("heldout", HELDOUT)):
        folder = out / name
        (folder / "inputs").mkdir(parents=True)
        (folder / "references").mkdir()
        rows = []
        for index, text in enumerate(prompts):
            use = (group[index % len(group)],)
            if name == "heldout":
                use += (group[(index + 3) % len(group)],)
            for voice in use:
                uid = f"fresh-{index+1:02d}-{voice:03d}"
                src = folder / "inputs" / (uid + ".npz")
                reference = folder / "references" / (uid + ".wav")
                spectra, durations = pilot.predict(network, vocab, text, voice)
                np.savez_compressed(src, spectra=spectra, durations=durations,
                    context=pilot.features(spectra, durations, voice, len(voices)))
                rows.append(dict(uid=uid, id=f"fresh-{index+1:02d}", text=text, voice=voices[voice]["name"],
                                 voice_index=voice, input=str(src), files={"say":str(reference)}))
        pilot.save(folder / "cases.json", rows)
        print(name, len(rows), "fresh voice and text cases", flush=True)


def reward_matrix(rows):
    return np.array([[t["reward"] for t in row["trials"]] for row in rows])


def subset_metrics(rows, choices):
    stats = {}
    for length in ("all", "short", "long"):
        indices = [i for i, row in enumerate(rows) if length == "all" or
                   ("short" if len(words(row["text"])) <= 5 else "long") == length]
        stats[length] = {label: pilot.statistics([rows[i]["trials"][routes[i]] for i in indices])
                         for label, routes in choices.items()}
        teacher = [rows[i]["teacher_edits"] for i in indices]
        stats[length]["say"] = dict(errors=sum(t["errors"] for t in teacher),
                                    words=sum(t["words"] for t in teacher))
    return stats


def evaluate(out):
    protocol = pilot.load(out / "protocol.json")
    prior = Path(protocol["prior"])
    short, short_context = pilot.data(prior / "train")
    fresh, fresh_context = pilot.data(out / "train")
    held, held_context = pilot.data(out / "heldout")
    contexts = np.concatenate([short_context, fresh_context])
    returns = reward_matrix(short + fresh)
    weights = np.concatenate([np.full(len(short), .5 / len(short)), np.full(len(fresh), .5 / len(fresh))])
    fixed = int(np.argmax(weights @ returns))
    choices = {s: np.full(len(held), i) for i, s in enumerate(pilot.STRATEGIES)}
    choices["prior-short-policy"] = pilot.routing_scores(held_context, pilot.read_policy(prior)).argmax(axis=1)
    choices["train-best-fixed"] = np.full(len(held), fixed)
    for label, allowed in (("mixed-policy", None),
                           ("guarded-policy", [s != "minimum-phase" for s in pilot.STRATEGIES])):
        destination = out / label
        destination.mkdir(exist_ok=True)
        pilot.save(destination / "protocol.json", protocol)
        params = pilot.train(contexts, returns, destination, weights=weights, allowed=allowed)
        choices[label] = pilot.routing_scores(held_context, params).argmax(axis=1)
    scores = subset_metrics(held, choices)
    pilot.save(out / "summary.json", dict(train_best_fixed=pilot.STRATEGIES[fixed], heldout=scores))
    cases = {r["uid"]:r for r in pilot.load(out/"heldout"/"cases.json")}
    audio, routing = [], []
    scored = (pilot.BASELINE, "griffin-12", "train-best-fixed", "prior-short-policy", "mixed-policy", "guarded-policy")
    for i, row in enumerate(held):
        case = cases[row["uid"]]
        case["files"].update({key: row["trials"][choices[key][i]]["wav"] for key in scored})
        case["group"] = "short" if len(words(row["text"])) <= 5 else "long"
        audio.append(case)
        routing.append(dict(uid=row["uid"], text=row["text"], voice=row["voice"],
                            actions={k:pilot.STRATEGIES[v[i]] for k,v in choices.items()}))
    pilot.save(out/"audio.json", audio)
    pilot.save(out/"routing.json", routing)
    for scope, stats in scores.items():
        print(scope, {k:(v["errors"],v["words"]) for k,v in stats.items()}, flush=True)


def latency(out):
    from time import perf_counter
    rows = pilot.load(out / "audio.json")
    rng = np.random.default_rng(pilot.SEED)
    plans = pilot.STRATEGIES[:2]
    medians = {plan: [] for plan in plans}
    for row in rows:
        with np.load(row["input"]) as s:
            spectra, durations = s["spectra"], s["durations"]
        samples = {plan: [] for plan in plans}
        for plan in plans:
            pilot.synthesize(spectra, durations, plan)
        for _ in range(5):
            for plan in rng.permutation(plans):
                start = perf_counter()
                pilot.synthesize(spectra, durations, plan)
                samples[plan].append(perf_counter() - start)
        for plan in plans:
            medians[plan].append(float(np.median(samples[plan])))
    summary = {plan: dict(median_ms=float(1000*np.median(values)), total_seconds=sum(values))
               for plan, values in medians.items()}
    pilot.save(out/"latency.json", summary)
    print(summary, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("prepare", "evaluate", "latency"):
        command = commands.add_parser(name)
        command.add_argument("out", type=Path)
        if name == "prepare":
            command.add_argument("prior", type=Path)
    args = cli.parse_args()
    if args.command == "prepare":
        prepare(args.out, args.prior)
    elif args.command == "evaluate":
        evaluate(args.out)
    else:
        latency(args.out)
