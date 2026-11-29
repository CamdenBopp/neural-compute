"""Matched-size regressors conditioned on examples, raw ARM64 bytes, or both."""

import mlx.core as mx
import mlx.nn as nn


class MachineRegressor(nn.Module):
    def __init__(self):
        super().__init__()
        self.examples = nn.Sequential(nn.Linear(2, 64), nn.Tanh(), nn.Linear(64, 64), nn.Tanh())
        self.bytes = nn.Embedding(257, 8)
        self.code = nn.Sequential(nn.Linear(64 * 8, 64), nn.Tanh())
        self.head = nn.Sequential(nn.Linear(129, 64), nn.Tanh(), nn.Linear(64, 64), nn.Tanh(), nn.Linear(64, 1))

    def features(self, support, code, query):
        demonstrations = mx.mean(self.examples(support), axis=1)
        compiled = self.code(self.bytes(code).reshape(code.shape[0], -1))
        return mx.concatenate([demonstrations, compiled, query], axis=-1)

    def __call__(self, support, code, query):
        return self.head(self.features(support, code, query))[..., 0]


class TraceRegressor(MachineRegressor):
    def __init__(self):
        super().__init__()
        self.trace_head = nn.Sequential(nn.Linear(129, 64), nn.Tanh(), nn.Linear(64, 24))

    def with_trace(self, support, code, query):
        features = self.features(support, code, query)
        return self.head(features)[..., 0], self.trace_head(features).reshape(-1, 8, 3)
