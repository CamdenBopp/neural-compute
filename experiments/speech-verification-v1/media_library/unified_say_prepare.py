"""Inventory installed say voices and build a balanced shared prompt bank."""
import argparse
import itertools
import json
from pathlib import Path
import random
import re
import subprocess

import mlx.core as mx
import numpy as np

from . import unified_core as speech
from . import unified_v2


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def prepare(checkpoint, output, samples):
    output.mkdir(parents=True, exist_ok=True)
    lines = subprocess.check_output(["say", "-v", "?"], text=True).splitlines()
    entries = []
    for line in lines:
        found = re.match(r"^(.*?)\s+([a-z]{2,3}_(?:[A-Z]{2}|[0-9]{3}))\s+#", line)
        if found:
            entries.append(dict(name=found[1].strip(), locale=found[2]))
    english = {}
    for voice in entries:
        if voice["locale"].startswith("en_"):
            english.setdefault(voice["name"], voice)
    voices = [dict(index=i, **voice) for i, voice in enumerate(english.values())]
    write_json(output / "inventory.json", dict(
        voices=voices, english_inventory_entries=sum(row["locale"].startswith("en_") for row in entries),
        other_locales=sorted({row["locale"] for row in entries if not row["locale"].startswith("en_")}),
        raw_inventory=lines,
    ))
    vocab = json.loads((checkpoint.parent / "vocabulary.json").read_text())
    write_json(output / "vocabulary.json", vocab)
    pools = []
    people = "he she we they you".split()
    actions = "get keep choose pack put move see read hear".split()
    objects = "book coat shirt cup key map chair name voice song joke".split()
    places = "shop gate lake farm tree wall road yard".split()
    pools.append([f"{who} can {action} the {obj}." for who, action, obj in itertools.product(people, actions, objects)])
    pools.append([f"{action} the {obj}." for action, obj in itertools.product(actions, objects)])
    pools.append([f"{action} near the {place}." for action, place in itertools.product(
        ("walk", "run", "stop", "turn"), places)])
    pools.append([f"Did {who} {action} the {obj}?" for who, action, obj in itertools.product(people, actions, objects)])
    rng = random.Random(29202)
    for pool in pools:
        rng.shuffle(pool)
    prior = Path("artifacts/source_filter/six-thousand/manifest.json")
    existing = {tuple(re.findall("[a-z]+", row["text"].lower())) for row in json.loads(prior.read_text())
                if row["split"] == "train"}
    prompts = []
    for i, line in enumerate(itertools.chain(*zip(*pools))):
        line = line.capitalize()
        if tuple(re.findall("[a-z]+", line.lower())) not in existing:
            prompts.append(line)
    # The shorter pool controls the balanced prefix. Add the unused longer-pool items once.
    used = set(prompts)
    available = [line.capitalize() for pool in pools for line in pool if line.capitalize() not in used]
    rng.shuffle(available)
    prompts += [p for p in available if tuple(re.findall("[a-z]+", p.lower())) not in existing]
    prompts = list(dict.fromkeys(prompts))
    if len(prompts) < samples + 6:
        raise ValueError("Insufficient distinct prompts")
    rendered = [dict(id=f"{i:04d}", text=text, split="train" if i < samples else "test")
                for i, text in enumerate(prompts[:samples+6])]
    write_json(output / "prompts.json", rendered)

    network = unified_v2.UnifiedV2(len(vocab))
    network.load_weights(str(checkpoint))
    refs = []
    lengths = []
    word_offsets = [0]
    for item in rendered:
        inputs = [mx.array(value) for value in speech.speech_inputs(item["text"], 1, vocab)]
        result = np.array(network("speech", inputs))
        mags = result[:, :-1].reshape(-1, speech.BANDS, speech.SPEECH_FRAMES).clip(0, 8)
        reduced = np.stack([chunk.mean(axis=1) for chunk in np.array_split(mags[:,:120], 12, axis=1)], axis=1)
        refs.extend(reduced.transpose(0, 2, 1))
        lengths.extend(np.exp(result[:, -1]).clip(.09, 1.0))
        word_offsets.append(len(refs))
    np.savez(output / "phonetic-alignment-reference.npz", spectra=np.asarray(refs, dtype=np.float16),
             durations=np.array(lengths, dtype=np.float32), offsets=np.array(word_offsets))
    print(len(voices), "unique English voice IDs;", len(rendered), "prompts per voice", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--samples", type=int, default=300)
    args = cli.parse_args()
    prepare(args.checkpoint, args.output, args.samples)
