"""Render a fixed set of new in-vocabulary sentences from old and upgraded weights."""
import argparse
import json
from pathlib import Path
import re

from . import unified_core as base
from . import unified_v2 as v2
from .unified_training import SPEECH_ROOT

PROMPTS = (
    "Stop near the gate, then read the green book.",
    "You will get the pink cup though we can see the blue cup.",
    "She will say that name then they can hear the voice.",
    "They can put the coat near the farm then walk with me.",
    "Will you read that book from the chair?",
    "Can he hear me from the farm gate?",
    "We can walk from the tree to the wall then turn.",
    "Did she put that map near the green chair?",
    "What will they see from the road then?",
    "Pack the cup then put the book with the map.",
    "He will read the red book then we can walk near the lake.",
    "Turn near the farm, stop with me, then get the key.",
)


def tokens(text):
    return re.findall("[a-z]+", text.lower())


def render(starter, updated, output):
    vocabulary = json.loads((starter.parent / "vocabulary.json").read_text())
    archive = json.loads((SPEECH_ROOT / "manifest.json").read_text())
    known = {tuple(tokens(row["text"])) for row in archive}
    rows = [dict(id=f"novel-{k+1:02d}", text=text, voice=k%3+1) for k, text in enumerate(PROMPTS)]
    assert all(set(tokens(row["text"])) <= set(vocabulary) and tuple(tokens(row["text"])) not in known for row in rows)
    output.mkdir(parents=True, exist_ok=True)
    (output / "speech-test.json").write_text(json.dumps(rows, indent=2))
    for label, cls, file in (("original", base.Unified, starter), ("distilled-temporal", v2.UnifiedV2, updated)):
        model = cls(len(vocabulary))
        model.load_weights(str(file))
        folder = output / label
        folder.mkdir(exist_ok=True)
        for row in rows:
            base.speech_preview(model, row["text"], row["voice"], vocabulary, folder / (row["id"] + ".wav"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("starter", type=Path)
    cli.add_argument("updated", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.starter, args.updated, args.output)
