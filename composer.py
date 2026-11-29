"""Bounded neural program inference and a frozen-expert search baseline."""

import itertools

import mlx.core as mx
import mlx.nn as nn
import numpy as np

from routing import validate_demonstrations


class ProgramComposer(nn.Module):
    """Infer up to three operation tokens from numerical task demonstrations.

    The caller specifies chain length and the grammar v <- op(v, original_y).
    The model selects tokens; no operation names/IDs are supplied in its input.
    """

    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(3, 128), nn.Tanh(), nn.Linear(128, 128), nn.Tanh())
        self.decoder = nn.Sequential(nn.Linear(129, 128), nn.Tanh(), nn.Linear(128, 9))

    def __call__(self, demonstrations, lengths):
        context = mx.mean(self.encoder(demonstrations), axis=1)
        features = mx.concatenate([context, lengths[:, None] / 3], axis=-1)
        return self.decoder(features).reshape(-1, 3, 3)


def infer_programs(model, demonstrations, lengths):
    demonstrations = validate_demonstrations(demonstrations)
    lengths = np.asarray(lengths)
    if lengths.shape != (len(demonstrations),) or not np.issubdtype(lengths.dtype, np.integer) or np.any((lengths < 1) | (lengths > 3)):
        raise ValueError('Provide one integer chain length in [1,3] per task')
    logits = model(mx.array(demonstrations), mx.array(lengths.astype(np.float32)))
    mx.eval(logits)
    tokens = np.array(mx.argmax(logits, axis=-1))
    return [tuple(int(t) for t in row[:length]) for row, length in zip(tokens, lengths)]


def execute_candidates(executor, sequences, coordinates):
    """Evaluate candidate programs in parallel using neural experts only."""
    sequences = np.asarray(sequences)
    coordinates = np.asarray(coordinates, dtype=np.float32)
    if sequences.ndim != 2 or not len(sequences) or not 1 <= sequences.shape[1] <= 3 or not np.issubdtype(sequences.dtype, np.integer) or np.any((sequences < 0) | (sequences > 2)):
        raise ValueError('Candidates must be a nonempty rectangular integer token array with tokens 0..2')
    if coordinates.ndim != 2 or coordinates.shape[1] != 2 or not np.all(np.isfinite(coordinates)) or np.any(np.abs(coordinates) > 1):
        raise ValueError('Coordinates must be finite [examples,2] values inside [-1,1]')
    x = mx.array(coordinates)
    value = mx.broadcast_to(x[:, 0], (len(sequences), len(coordinates)))
    second = mx.broadcast_to(x[:, 1], value.shape)
    for step in range(sequences.shape[1]):
        choice = mx.array(sequences[:, step].astype(np.int32))[:, None]
        value = executor.step(value, second, choice)
    mx.eval(value)
    return np.array(value)


def search_program(executor, demonstrations, length, candidates=None):
    """Conventional exhaustive search: select smallest neural support residual.

    This is a baseline and optional fallback, not a learned graph-discovery claim.
    It needs requested input/output examples but no analytic target function.
    """
    if not isinstance(length, (int, np.integer)) or not 1 <= length <= 3:
        raise ValueError('Search length must be in [1,3]')
    demonstrations = validate_demonstrations(np.asarray(demonstrations)[None, ...])[0]
    candidates = list(itertools.product(range(3), repeat=length)) if candidates is None else list(candidates)
    if not candidates or any(len(s) != length for s in candidates):
        raise ValueError('Candidates must match the specified chain length')
    predictions = execute_candidates(executor, candidates, demonstrations[:, :2])
    residuals = np.mean((predictions - demonstrations[:, 2]) ** 2, axis=1)
    index = int(np.argmin(residuals))
    return tuple(candidates[index]), float(np.sqrt(residuals[index]))
