"""Compare one and two depth views with matched models and held-out objects."""
import argparse
import json
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from . import streamed_shapes as shape
from . import unified_core as model
from . import unified_training as study


def observations(volumes):
    front = shape.views(volumes)
    orthogonal = volumes.transpose(0, 2, 3, 1)
    side = shape.views(orthogonal)

    def masks(grid):
        nonempty = grid.any(axis=-1)
        first = grid.argmax(axis=-1)
        plane = np.arange(shape.GRID)
        visible = nonempty[..., None] & (plane == first[..., None])
        hidden = nonempty[..., None] & (plane > first[..., None])
        return visible, hidden

    front_visible, front_hidden = masks(volumes)
    side_visible, side_hidden = (v.transpose(0, 3, 1, 2) for v in masks(orthogonal))
    return front, side, front_visible, front_hidden, side_visible, side_hidden


def variants(parent):
    first = model.Unified(1, tasks=("shape",))
    second = model.Unified(1, tasks=("shape",))
    for network in (first, second):
        network.update(dict(core=parent.core.parameters(), shape_output=parent.shape_output.parameters()))
        network.shape_input = nn.Linear(2 * shape.GRID**2, model.WIDTH)
        network.shape_input.update(dict(
            weight=mx.concatenate([parent.shape_input.weight, mx.zeros_like(parent.shape_input.weight)], axis=1),
            bias=parent.shape_input.bias))
    return first, second


def overlap(prediction, target, region):
    axes = (1, 2, 3)
    a, b = prediction & region, target & region
    shares = (a & b).sum(axis=axes)
    totals = (a | b).sum(axis=axes)
    return np.divide(shares, totals, out=np.zeros_like(shares, dtype=float), where=totals > 0)


def evaluate(first, second, data, grids):
    front, side, _, hidden, side_visible, side_hidden = data
    two_hidden = hidden & side_hidden
    one_raw = np.array(first("shape", mx.array(np.concatenate([front, np.zeros_like(side)], axis=1)))) >= 0
    two_raw = np.array(second("shape", mx.array(np.concatenate([front, side], axis=1)))) >= 0
    one_raw = one_raw.reshape(grids.shape)
    two_raw = two_raw.reshape(grids.shape)
    results = {}
    for mode, pred in (
        ("one_view", one_raw),
        ("one_view_plus_measured_side", side_visible | (one_raw & side_hidden)),
        ("two_view", side_visible | (two_raw & side_hidden)),
    ):
        results[mode] = dict(hidden_from_front=float(overlap(pred, grids, hidden).mean()),
                             hidden_from_both=float(overlap(pred, grids, two_hidden).mean()))
    return results


def run(checkpoint, data_path, output, steps):
    vocabulary = json.loads((checkpoint.parent / "vocabulary.json").read_text())
    parent = model.Unified(len(vocabulary))
    parent.load_weights(str(checkpoint))
    nets = variants(parent)
    with np.load(data_path / "shape-train.npz", allow_pickle=False) as archive:
        volumes = np.unpackbits(archive["packed"], axis=1, count=shape.GRID**3).astype(bool)
        volumes = volumes.reshape((-1,) + (shape.GRID,) * 3)
    with np.load(study.SHAPE_EVAL / "holdout.npz", allow_pickle=False) as archive:
        heldout = archive["voxels"]
    data = observations(heldout)
    before = evaluate(*nets, data, heldout)
    rng = np.random.default_rng(779321)

    def loss(network, x, y):
        logits = network("shape", x)
        return mx.mean(nn.losses.binary_cross_entropy(logits, y, reduction="none") * (1 + 3 * y))

    gradients = [nn.value_and_grad(network, loss) for network in nets]
    optimizers = [optim.Adam(.00015), optim.Adam(.00015)]
    for step in range(steps):
        selected = volumes[rng.integers(len(volumes), size=24)]
        batch = np.stack([grid.transpose(rng.permutation(3)) for grid in selected])
        front, side, *_ = observations(batch)
        y = mx.array(batch.reshape(len(batch), -1), dtype=mx.float32)
        for model_id, (network, grad, optimizer) in enumerate(zip(nets, gradients, optimizers)):
            second = side if model_id else np.zeros_like(side)
            x = mx.array(np.concatenate([front, second], axis=1))
            value, g = grad(network, x, y)
            optimizer.update(network, g)
            mx.eval(network.parameters(), optimizer.state, value)
        if (step + 1) % 250 == 0:
            print("updates per arm", step + 1, flush=True)

    after = evaluate(*nets, data, heldout)
    stats = dict(steps=steps, training_shapes=len(volumes), heldout_shapes=len(heldout),
                 hidden_voxels_front=int(data[3].sum()), hidden_voxels_both=int((data[3] & data[5]).sum()),
                 before=before, after=after)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(stats, indent=2))
    print(stats, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint", type=Path)
    cli.add_argument("data", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--steps", type=int, default=1000)
    args = cli.parse_args()
    run(args.checkpoint, args.data, args.output, args.steps)
