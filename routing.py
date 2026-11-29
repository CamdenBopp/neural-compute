"""Infer an operation from demonstrations, then evaluate a supplied graph.

Inference accepts only numerical support triples (a, b, output). Operation names
and IDs appear in training/evaluation labels, never as selector input.
"""

import numpy as np
import mlx.core as mx
import mlx.nn as nn

from primitives import load_model


class Selector(nn.Module):
    """A permutation-invariant set encoder for (a, b, output) demonstrations."""

    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(3, 64), nn.Tanh(), nn.Linear(64, 64), nn.Tanh())
        # Three supported experts plus an explicit inconsistent/unsupported class.
        self.classifier = nn.Sequential(nn.Linear(64, 64), nn.Tanh(), nn.Linear(64, 4))

    def __call__(self, demonstrations):
        return self.classifier(mx.mean(self.encoder(demonstrations), axis=-2))


def validate_demonstrations(demonstrations):
    array = np.asarray(demonstrations, dtype=np.float32)
    if array.ndim != 3 or array.shape[0] < 1 or array.shape[1] < 1 or array.shape[2] != 3:
        raise ValueError('Expected [operations, examples, (a, b, output)]')
    if not np.all(np.isfinite(array)) or np.any(np.abs(array) > 1):
        raise ValueError('Demonstrations must be finite and inside [-1, 1]')
    # MLX's NumPy/DLPack conversion cannot consume negative strides.
    return np.ascontiguousarray(array)


def select(selector, demonstrations):
    demonstrations = validate_demonstrations(demonstrations)
    logits = selector(mx.array(demonstrations))
    choices = mx.argmax(logits, axis=-1)
    mx.eval(logits, choices)
    return np.array(choices), np.array(mx.softmax(logits, axis=-1))


class Executor:
    """Fixed graph interpreter with a learned selector and frozen neural experts.

    Graph node = (demonstration-bank index, left-register index, right-register
    index). Two initial registers hold x and y; each node appends one register.
    Graph references are specified by the caller, not inferred by the selector.
    """

    def __init__(self, directory):
        self.sine = load_model(directory / 'compute.safetensors')
        self.multiply = load_model(directory / 'multiply.safetensors', 2)
        self.decay = load_model(directory / 'decay.safetensors')

    def candidates(self, a, b):
        a, b = mx.clip(a, -1, 1), mx.clip(b, -1, 1)
        return mx.stack([
            self.sine((a / 2)[..., None])[..., 0],
            self.multiply(mx.stack([a, b], axis=-1))[..., 0],
            self.decay(((a + 1) / 2)[..., None])[..., 0],
        ], axis=-1)

    def step(self, a, b, choice):
        # Shared normalized domain. Evaluate all experts and hard-gate the result.
        candidates = self.candidates(a, b)
        return mx.clip(mx.sum(candidates * mx.eye(3)[choice], axis=-1), -1, 1)

    def run(self, graph, coordinates, choices, batch_size=8192):
        coords = np.asarray(coordinates, dtype=np.float32)
        choices = np.asarray(choices)
        if coords.ndim < 1 or coords.shape[-1] != 2:
            raise ValueError('Coordinates must end in two input registers')
        if not np.all(np.isfinite(coords)) or np.any(np.abs(coords) > 1):
            raise ValueError('Input registers must be finite and inside [-1, 1]')
        if choices.ndim != 1 or not np.issubdtype(choices.dtype, np.integer) or np.any((choices < 0) | (choices > 2)):
            raise ValueError('Choices must be supported expert indices 0..2; class 3 is rejected')
        if not graph:
            raise ValueError('A graph must contain at least one operation')
        for node, (operation, left, right) in enumerate(graph):
            if any(not isinstance(i, (int, np.integer)) for i in (operation, left, right)):
                raise ValueError('Graph references must be integers')
            if not 0 <= operation < len(choices) or not 0 <= left < node + 2 or not 0 <= right < node + 2:
                raise ValueError('Graph references must point to existing operations/registers')
        flat = coords.reshape(-1, 2)
        result = []
        for start in range(0, len(flat), batch_size):
            batch = mx.array(flat[start:start + batch_size])
            registers = [batch[:, 0], batch[:, 1]]
            for operation, left, right in graph:
                registers.append(self.step(registers[left], registers[right], int(choices[operation])))
            mx.eval(registers[-1])
            result.append(np.array(registers[-1]))
        return np.concatenate(result).reshape(coords.shape[:-1]) if result else np.empty(coords.shape[:-1])
