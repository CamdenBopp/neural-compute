"""One MLX checkpoint for known-word speech, CAD instructions and depth completion."""
import argparse
import json
from pathlib import Path
import re

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from scipy.io.wavfile import write

from . import mounting_plate as cad
from . import mounting_study as plate
from . import streamed_shapes as shape
from .speech_render import FFT, HOP, RATE, interpolate, waveform

TASKS = ("speech", "cad", "shape")
WIDTH = 256
SPEECH_FRAMES = 48
BANDS = 129


class Residual(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = nn.Sequential(nn.LayerNorm(WIDTH), nn.Linear(WIDTH, WIDTH * 2),
                                    nn.GELU(), nn.Linear(WIDTH * 2, WIDTH))

    def __call__(self, hidden):
        return hidden + 0.5 * self.layers(hidden)


class Unified(nn.Module):
    """Shallow format adapters surround the same trainable computation for every task."""

    def __init__(self, vocabulary, tasks=TASKS):
        super().__init__()
        self.tasks = tasks
        if "speech" in tasks:
            self.words = nn.Embedding(vocabulary, 64)
            self.speech_input = nn.Linear(64 * 3 + 6, WIDTH)
            self.speech_output = nn.Linear(WIDTH, BANDS * SPEECH_FRAMES + 1)
        if "cad" in tasks:
            self.cad_input = nn.Linear(plate.MEASUREMENTS * 5, WIDTH)
            self.cad_output = nn.Linear(WIDTH, plate.MAX_LENGTH * (plate.PAD + 1))
        if "shape" in tasks:
            self.shape_input = nn.Linear(shape.GRID**2, WIDTH)
            self.shape_output = nn.Linear(WIDTH, shape.GRID**3)
        self.core = nn.Sequential(Residual(), Residual(), Residual(), nn.LayerNorm(WIDTH))

    def __call__(self, task, x):
        if task == "speech":
            ids, flags = x
            x = mx.concatenate([self.words(ids).reshape(len(ids), -1), flags], axis=-1)
        adapter = getattr(self, task + "_input")
        decode = getattr(self, task + "_output")
        return decode(self.core(adapter(x)))


def speech_inputs(text, voice, vocabulary):
    tokens = re.findall("[a-z]+", text.lower())
    if not tokens or voice not in (1, 2, 3):
        raise ValueError("Speech requires a sentence and teacher voice 1, 2 or 3")
    index = {word: i for i, word in enumerate(vocabulary)}
    missing = sorted(set(tokens) - index.keys())
    if missing:
        raise ValueError("Words absent from the training vocabulary: " + ", ".join(missing))
    ids = [index[word] for word in tokens]
    breaks = {len(re.findall("[a-z]+", text[:m.start()].lower())) - 1 for m in re.finditer("[,;]", text)}
    context = [[ids[max(i - 1, 0)], word, ids[min(i + 1, len(ids) - 1)]] for i, word in enumerate(ids)]
    flags = [[i == 0, i == len(ids) - 1, i in breaks, voice == 1, voice == 2, voice == 3]
             for i in range(len(ids))]
    return np.asarray(context, dtype=np.int32), np.asarray(flags, dtype=np.float32)


def speech_preview(network, text, voice, vocabulary, output):
    inputs = [mx.array(x) for x in speech_inputs(text, voice, vocabulary)]
    prediction = np.array(network("speech", inputs))
    durations = np.exp(np.clip(prediction[:, -1], -3, 1))
    audio = waveform(prediction[:, :-1].reshape(-1, BANDS, SPEECH_FRAMES), durations)
    write(output, RATE, np.rint(audio * 32767).astype("<i2"))


def cad_program(network, blueprint, library=(), budget=5000):
    logits = network("cad", mx.array(plate.encode(blueprint)[None])).reshape(plate.MAX_LENGTH, plate.PAD + 1)
    return plate.search(blueprint, np.array(nn.log_softmax(logits, axis=-1)), library,
                        cap=budget, fuel=budget * 13 // 10)


def mesh_from_voxels(voxels):
    points = np.argwhere(voxels) / shape.GRID - 0.5
    if not len(points):
        raise ValueError("Mesh has no occupied voxels")
    return cad.trimesh.voxel.ops.multibox(points, pitch=1 / shape.GRID, remove_internal_faces=True)


def complete(network, depth):
    depth = np.asarray(depth, dtype=np.float32)
    if depth.shape != (shape.GRID, shape.GRID) or not np.isfinite(depth).all() or np.any((depth < 0) | (depth > 1)):
        raise ValueError("Expected a finite 24x24 normalized depth map in [0, 1]")
    scores = np.array(network("shape", mx.array(depth[None].reshape(1, -1)))).reshape((shape.GRID,) * 3)
    surface = np.zeros(scores.shape, dtype=bool)
    x, y = np.nonzero(depth)
    surface[x, y, np.clip(np.rint(shape.GRID * (1 - depth[x, y])).astype(int), 0, shape.GRID - 1)] = True
    return surface | ((scores >= 0) & (np.cumsum(surface, axis=-1) > 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    modes = parser.add_subparsers(dest="task", required=True)
    speech = modes.add_parser("speech")
    speech.add_argument("text")
    speech.add_argument("output", type=Path)
    speech.add_argument("--voice", type=int, default=1, choices=(1, 2, 3))
    model_shape = modes.add_parser("shape")
    model_shape.add_argument("depth", type=Path, help="24x24 normalized NumPy depth map")
    model_shape.add_argument("output", type=Path)
    model_cad = modes.add_parser("cad")
    model_cad.add_argument("blueprint", type=Path, help="JSON containing two-size coordinate rows")
    model_cad.add_argument("output", type=Path, help="Machining program JSON")
    model_cad.add_argument("--budget", type=int, default=20000)
    args = parser.parse_args()
    vocab = json.loads((args.checkpoint.parent / "vocabulary.json").read_text())
    network = Unified(len(vocab))
    network.load_weights(str(args.checkpoint))
    if args.task == "speech":
        speech_preview(network, args.text, args.voice, vocab, args.output)
    elif args.task == "shape":
        mesh_from_voxels(complete(network, np.load(args.depth, allow_pickle=False))).export(args.output)
    else:
        blueprint = json.loads(args.blueprint.read_text())
        program, _, candidates, _ = cad_program(network, blueprint, budget=args.budget)
        if program is None:
            parser.error(f"No verified program recovered after {candidates} candidate extensions")
        args.output.write_text(json.dumps(dict(instructions=[cad.NAMES[op] for op in program]), indent=2))


if __name__ == "__main__":
    main()
