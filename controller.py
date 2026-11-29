"""A state-conditioned learned next-operation policy and bounded beam decoder."""

import json
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np

from routing import validate_demonstrations


class StepController(nn.Module):
    def __init__(self, residual_features=True):
        super().__init__()
        self.residual_features = residual_features
        self.encoder = nn.Sequential(nn.Linear(12, 128), nn.Tanh(), nn.Linear(128, 128), nn.Tanh())
        self.policy = nn.Sequential(nn.Linear(129, 128), nn.Tanh(), nn.Linear(128, 3))

    def __call__(self, observations, remaining):
        # Candidate errors are an explicit architectural prior, computed inside
        # the network. Training still learns which operation to select.
        residual = observations[..., 3:] - observations[..., 2:3]
        extra = mx.concatenate([residual, residual ** 2], axis=-1)
        if not self.residual_features:
            extra = mx.zeros_like(extra)
        embedded = self.encoder(mx.concatenate([observations, extra], axis=-1))
        pooled = mx.mean(embedded, axis=1)
        return self.policy(mx.concatenate([pooled, remaining[:, None] / 3], axis=-1))


def observe(executor, current, second, desired):
    candidates = executor.candidates(current, second)
    base = mx.stack([current, second, desired], axis=-1)
    return mx.concatenate([base, candidates], axis=-1), candidates


def load_controller(directory):
    directory = Path(directory)
    config = json.loads((directory / 'controller.json').read_text())
    if config['version'] != 1:
        raise ValueError('Unknown controller architecture version')
    model = StepController(residual_features=config['residual_features'])
    model.load_weights(str(directory / 'controller.safetensors'))
    mx.eval(model.parameters())
    return model


def execute_sequence(executor, sequence, coordinates):
    graph = [(token, 0 if i == 0 else i + 1, 1) for i, token in enumerate(sequence)]
    return executor.run(graph, coordinates, np.array([0, 1, 2]))


def decode(model, executor, demonstrations, length, beam_width=1):
    if not isinstance(length, (int, np.integer)) or not 1 <= length <= 8:
        raise ValueError('Provide an integer chain length in [1,8]')
    if not isinstance(beam_width, (int, np.integer)) or not 1 <= beam_width <= 8:
        raise ValueError('Beam width must be an integer in [1,8]')
    demonstrations = validate_demonstrations(np.asarray(demonstrations)[None, ...])[0]
    current = demonstrations[None, :, 0]
    original_second, desired = demonstrations[:, 1], demonstrations[:, 2]
    prefixes, scores = [()], np.array([0.0])
    expanded = 0
    for step in range(length):
        second = np.broadcast_to(original_second, current.shape)
        goal = np.broadcast_to(desired, current.shape)
        observations, candidates = observe(executor, mx.array(current), mx.array(second), mx.array(goal))
        logits = model(observations, mx.full((len(prefixes),), length - step, dtype=mx.float32))
        log_probabilities = logits - mx.logsumexp(logits, axis=-1, keepdims=True)
        mx.eval(log_probabilities, candidates)
        candidate_values = np.clip(np.array(candidates), -1, 1)
        combined = scores[:, None] + np.array(log_probabilities)
        expanded += combined.size
        indices = np.argsort(combined.ravel())[::-1][:beam_width]
        parents, tokens = np.divmod(indices, 3)
        prefixes = [prefixes[int(parent)] + (int(token),) for parent, token in zip(parents, tokens)]
        scores = combined.ravel()[indices]
        current = candidate_values[parents, :, tokens]
    residuals = np.sqrt(np.mean((current - desired[None, :]) ** 2, axis=1))
    best = int(np.argmin(residuals))
    return {'top_policy_program': prefixes[0], 'verified_beam_program': prefixes[best],
            'top_policy_support_rmse': float(residuals[0]), 'verified_support_rmse': float(residuals[best]),
            'final_beam': prefixes, 'expanded_candidate_edges': expanded}
