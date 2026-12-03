"""Shared checkpoint with optional second depth view, temporal speech and typed CAD."""
import argparse
import json
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from scipy.io.wavfile import write

from . import mounting_plate as cad
from . import mounting_study as plate
from . import streamed_shapes as shape
from . import unified_core as previous

PLAN_SLOTS = 6
PLAN_RANGE = 11
LATENT = 96


class TemporalSpeech(nn.Module):
    def __init__(self):
        super().__init__()
        self.context_delta = nn.Linear(198, previous.WIDTH)
        self.context_delta.weight = mx.zeros_like(self.context_delta.weight)
        self.context_delta.bias = mx.zeros_like(self.context_delta.bias)
        self.bridge = nn.Sequential(nn.Linear(previous.WIDTH, 256), nn.GELU(), nn.Linear(256, LATENT))
        self.timeline = nn.Linear(LATENT, 48 * 24)
        self.acoustics = nn.Sequential(nn.Conv1d(48, 96, 5, padding=2), nn.GELU(),
                                       nn.Conv1d(96, 96, 5, padding=2), nn.GELU(),
                                       nn.Conv1d(96, previous.BANDS, 1))

    def spectrum(self, latent, frames=previous.SPEECH_FRAMES):
        sequence = self.timeline(latent).reshape(-1, 48, 24).transpose(0, 2, 1)
        time = mx.linspace(0, 23, frames)
        low = mx.floor(time).astype(mx.int32)
        high = mx.minimum(low + 1, 23)
        weight = (time - low)[None, :, None]
        upsampled = sequence[:, low, :] * (1 - weight) + sequence[:, high, :] * weight
        return self.acoustics(upsampled).transpose(0, 2, 1)

    def import_teacher(self, targets):
        self.timeline.update({name: mx.array(targets[f"timeline.{name}"]) for name in ("weight", "bias")})
        for i in (0, 2, 4):
            self.acoustics.layers[i].update(dict(
                weight=mx.array(targets[f"acoustics.{i}.weight"].transpose(0, 2, 1)),
                bias=mx.array(targets[f"acoustics.{i}.bias"]),
            ))


class Fusion(nn.Module):
    def __init__(self):
        super().__init__()
        self.side = nn.Linear(shape.GRID**2, previous.WIDTH)
        self.side.weight = mx.zeros_like(self.side.weight)
        self.side.bias = mx.zeros_like(self.side.bias)
        self.residual = nn.Linear(previous.WIDTH, previous.WIDTH)
        self.residual.weight = mx.zeros_like(self.residual.weight)
        self.residual.bias = mx.zeros_like(self.residual.bias)


class TypedPlan(nn.Module):
    def __init__(self):
        super().__init__()
        self.answers = nn.Linear(2 * PLAN_SLOTS, previous.WIDTH)
        self.slot = nn.Embedding(PLAN_SLOTS, 48)
        self.rule = nn.Embedding(PLAN_SLOTS * PLAN_RANGE, 48)
        self.predict = nn.Sequential(nn.Linear(previous.WIDTH + 96, 128), nn.GELU(), nn.Linear(128, PLAN_RANGE))

    def __call__(self, context, values, condition=True):
        indices = mx.arange(PLAN_SLOTS)
        position = self.slot(indices)
        embeddings = self.rule(values + indices * PLAN_RANGE)
        summed = mx.cumsum(embeddings, axis=1)
        prior = mx.concatenate([mx.zeros_like(summed[:, :1]), summed[:, :-1]], axis=1)
        if not condition:
            prior = mx.zeros_like(prior)
        features = mx.concatenate((
            mx.broadcast_to(context[:, None], (len(values), PLAN_SLOTS, previous.WIDTH)),
            mx.broadcast_to(position, (len(values), PLAN_SLOTS, 48)), prior,
        ), axis=-1)
        return self.predict(features)


class UnifiedV2(previous.Unified):
    def __init__(self, vocabulary):
        super().__init__(vocabulary)
        self.temporal = TemporalSpeech()
        self.fusion = Fusion()
        self.plan = TypedPlan()

    def speech_latent(self, ids, flags):
        features = mx.concatenate([self.words(ids).reshape(len(ids), -1), flags], axis=-1)
        context = self.speech_input(features) + self.temporal.context_delta(features)
        return self.temporal.bridge(self.core(context))

    def __call__(self, task, x):
        if task == "speech":
            ids, flags = x
            latent = self.speech_latent(ids, flags)
            duration = super().__call__(task, x)[:, -1:]
            spectrum = self.temporal.spectrum(latent)
            return mx.concatenate([spectrum.reshape(len(ids), -1), duration], axis=-1)
        if task == "shape-two":
            front, side = x
            first = self.shape_input(front)
            delta = self.fusion.side(side)
            hidden = self.core(first + delta)
            return self.shape_output(hidden + self.fusion.residual(hidden))
        return super().__call__(task, x)

    def plan_logits(self, design, known, values, condition=True):
        context = self.core(self.cad_input(design) + self.plan.answers(known))
        return self.plan(context, values, condition)


def two_view_completion(network, front, side):
    front, side = (np.asarray(value, dtype=np.float32) for value in (front, side))
    for depth in (front, side):
        if depth.shape != (shape.GRID, shape.GRID) or not np.isfinite(depth).all() or np.any((depth < 0) | (depth > 1)):
            raise ValueError("Expected finite 24×24 depth maps in [0, 1]")
    result = np.array(network("shape-two", tuple(mx.array(v.reshape(1, -1)) for v in (front, side))))
    result = result.reshape((shape.GRID,) * 3) >= 0
    slices = np.arange(shape.GRID)
    front_z = np.rint(shape.GRID * (1 - front)).astype(int)
    side_x = np.rint(shape.GRID * (1 - side)).astype(int)
    visible_front = (front[..., None] > 0) & (slices == front_z[..., None])
    visible_side = (side[None] > 0) & (slices[:, None, None] == side_x[None])
    allow_front = (front[..., None] > 0) & (slices >= front_z[..., None])
    allow_side = (side[None] > 0) & (slices[:, None, None] >= side_x[None])
    if np.any(visible_front & ~allow_side) or np.any(visible_side & ~allow_front):
        raise ValueError("Depth views disagree in the shared coordinate frame")
    return visible_front | visible_side | (result & allow_front & allow_side)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint", type=Path)
    tasks = cli.add_subparsers(dest="task", required=True)
    speech = tasks.add_parser("speech")
    speech.add_argument("text")
    speech.add_argument("output", type=Path)
    speech.add_argument("--voice", type=int, default=1, choices=(1, 2, 3))
    geometry = tasks.add_parser("shape")
    geometry.add_argument("front", type=Path)
    geometry.add_argument("output", type=Path)
    geometry.add_argument("--side", type=Path)
    layout = tasks.add_parser("cad")
    layout.add_argument("drawing", type=Path)
    layout.add_argument("output", type=Path)
    args = cli.parse_args()
    vocab = json.loads((args.checkpoint.parent / "vocabulary.json").read_text())
    network = UnifiedV2(len(vocab))
    network.load_weights(str(args.checkpoint))
    if args.task == "speech":
        previous.speech_preview(network, args.text, args.voice, vocab, args.output)
    elif args.task == "shape":
        depth = np.load(args.front, allow_pickle=False)
        completed = (two_view_completion(network, depth, np.load(args.side, allow_pickle=False))
                     if args.side else previous.complete(network, depth))
        previous.mesh_from_voxels(completed).export(args.output)
    else:
        from .unified_plan_study import interactive
        interactive(network, args.drawing, args.output)


if __name__ == "__main__":
    main()
