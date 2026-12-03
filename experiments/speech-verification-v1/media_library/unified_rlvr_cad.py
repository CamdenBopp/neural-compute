"""Evaluate CAD proposals before and after reward training without constrained search."""
import argparse
import json
from pathlib import Path

import mlx.core as mx
import numpy as np

from . import mounting_plate as cad
from . import mounting_study as plate
from . import unified_core as model
from . import unified_training as study
from .unified_rlvr import cad_reward

CAPS = (1, 24, 96)
SEED = 164777


def test(directory, initial):
    vocab = json.loads((directory / "vocabulary.json").read_text())
    cases = json.loads((study.CAD_ROOT / "results.json").read_text())
    blueprints = np.array([plate.encode(case["blueprint"]) for case in cases])
    references = np.full((len(cases), plate.MAX_LENGTH), plate.PAD)
    for i, case in enumerate(cases):
        references[i, :len(case["teacher"])] = case["teacher"]
    rng = np.random.default_rng(SEED)
    draw = rng.random((len(cases), CAPS[-1], plate.MAX_LENGTH, plate.PAD + 1))
    gumbel = -np.log(-np.log(draw))
    results = {}
    for key, checkpoint in (
        ("initial", initial),
        ("longer_supervised", directory / "longer-supervised.safetensors"),
        ("rlvr", directory / "unified.safetensors"),
    ):
        net = model.Unified(len(vocab))
        net.load_weights(str(checkpoint))
        logits = np.array(net("cad", mx.array(blueprints))).reshape(len(cases), plate.MAX_LENGTH, plate.PAD + 1)
        commands = (logits[:, None] + gumbel).argmax(axis=-1)
        _, matches = cad_reward(commands, references)
        rows = []
        for i, case in enumerate(cases):
            target = cad.symbolic_layout(case["teacher"])
            verified = None
            sample_index = None
            for index in np.flatnonzero(matches[i]):
                sample = commands[i, index].tolist()
                program = sample[:sample.index(plate.PAD)] if plate.PAD in sample else sample
                layout = cad.symbolic_layout(program)
                outcomes = plate.evaluation(lambda w, d: cad.locations(layout, w, d), target)
                if plate.passed(outcomes):
                    verified, sample_index = program, int(index)
                    break
            rows.append(dict(seed=case["seed"], index=case["index"], first_verified_draw=sample_index,
                             program=verified, checks=outcomes if verified is not None else []))
        results[key] = rows
    summary = {key: {str(cap): sum(row["first_verified_draw"] is not None and row["first_verified_draw"] < cap
                                   for row in rows) for cap in CAPS} for key, rows in results.items()}
    result = dict(tasks=len(cases), seed=SEED, sampled_without_constrained_search=True, summary=summary, trials=results)
    (directory / "cad-sampled.json").write_text(json.dumps(result, indent=2))
    print(summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("initial", type=Path)
    args = parser.parse_args()
    test(args.run, args.initial)
