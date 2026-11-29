"""Shared numerical cores and explicit native/structured controls.

Operation IDs are supplied: this module tests execution and representation
sharing, not autonomous program discovery or instruction understanding.
"""

import math

import mlx.core as mx
import mlx.nn as nn
import numpy as np


OPERATIONS = ['mean_add', 'multiply', 'sine', 'decay']


def native_values(coordinates):
    a, b = coordinates[..., 0], coordinates[..., 1]
    return mx.stack([(a + b) / 2, a * b, mx.sin(math.pi * a), mx.exp(-3 * (a + 1))], axis=-1)


def oracle_values(coordinates):
    x = np.asarray(coordinates, dtype=np.float64)
    a, b = x[..., 0], x[..., 1]
    return np.stack([(a + b) / 2, a * b, np.sin(np.pi * a), np.exp(-3 * (a + 1))], axis=-1)


def mlp(inputs, width):
    return nn.Sequential(nn.Linear(inputs, width), nn.Tanh(), nn.Linear(width, width), nn.Tanh(), nn.Linear(width, 1))


class IndependentCore(nn.Module):
    def __init__(self):
        super().__init__()
        self.experts = [mlp(2, 32) for _ in OPERATIONS]

    def __call__(self, coordinates, operations):
        values = mx.concatenate([expert(coordinates) for expert in self.experts], axis=-1)
        return mx.take_along_axis(values, operations[..., None], axis=-1)[..., 0]


class SharedCore(nn.Module):
    def __init__(self):
        super().__init__()
        self.network = mlp(6, 64)

    def __call__(self, coordinates, operations):
        conditioning = mx.eye(4)[operations]
        return self.network(mx.concatenate([coordinates, conditioning], axis=-1))[..., 0]


class MixtureCore(nn.Module):
    def __init__(self):
        super().__init__()
        self.experts = [mlp(2, 32) for _ in OPERATIONS]
        self.gate = nn.Sequential(nn.Linear(4, 16), nn.Tanh(), nn.Linear(16, 4))

    def routing(self, operations):
        return mx.softmax(self.gate(mx.eye(4)[operations]), axis=-1)

    def __call__(self, coordinates, operations):
        values = mx.concatenate([expert(coordinates) for expert in self.experts], axis=-1)
        return mx.sum(values * self.routing(operations), axis=-1)


class NativeCore(nn.Module):
    def __call__(self, coordinates, operations):
        return mx.take_along_axis(native_values(coordinates), operations[..., None], axis=-1)[..., 0]


class RoutedNativeCore(nn.Module):
    def __init__(self):
        super().__init__()
        self.gate = nn.Linear(4, 4)

    def routing(self, operations):
        return mx.softmax(self.gate(mx.eye(4)[operations]), axis=-1)

    def candidate_values(self, coordinates):
        return native_values(coordinates)

    def __call__(self, coordinates, operations):
        return mx.sum(self.candidate_values(coordinates) * self.routing(operations), axis=-1)


class ParameterizedCore(RoutedNativeCore):
    def __init__(self):
        super().__init__()
        self.linear = nn.Linear(2, 1, bias=False)
        self.product_gain = mx.random.uniform(0.5, 1.5, (1,))
        self.periodic_parameters = mx.array([3.0, 1.0, 0.0]) + mx.random.uniform(-0.1, 0.1, (3,))
        self.exponential_parameters = mx.array([2.8, 0.0]) + mx.random.uniform(-0.1, 0.1, (2,))

    def candidate_values(self, coordinates):
        a, b = coordinates[..., 0], coordinates[..., 1]
        frequency, amplitude, phase = self.periodic_parameters
        rate, bias = self.exponential_parameters
        values = mx.stack([self.linear(coordinates)[..., 0], self.product_gain[0] * a * b,
                           amplitude * mx.sin(frequency * a + phase), mx.exp(bias - rate * (a + 1))], axis=-1)
        return values


class HardRoutedCore(nn.Module):
    def __init__(self, core):
        super().__init__()
        self.core = core

    def __call__(self, coordinates, operations):
        if isinstance(self.core, MixtureCore):
            values = mx.concatenate([expert(coordinates) for expert in self.core.experts], axis=-1)
        else:
            values = self.core.candidate_values(coordinates)
        choices = mx.argmax(self.core.routing(operations), axis=-1)
        return mx.take_along_axis(values, choices[..., None], axis=-1)[..., 0]


MODELS = {'independent_mlp': IndependentCore, 'shared_mlp': SharedCore, 'soft_moe': MixtureCore,
          'native_routed': RoutedNativeCore, 'parameterized_routed': ParameterizedCore,
          'native_oracle': NativeCore}


def validate_batch(coordinates, operations):
    coordinates = np.asarray(coordinates, dtype=np.float32)
    operations = np.asarray(operations)
    if coordinates.ndim != 2 or coordinates.shape[-1] != 2 or not np.all(np.isfinite(coordinates)):
        raise ValueError('Coordinates must be finite [batch,2] values')
    if operations.shape != (len(coordinates),) or not np.issubdtype(operations.dtype, np.integer) or np.any((operations < 0) | (operations >= 4)):
        raise ValueError('Supply one integer operation code in [0,3] per coordinate')
    return np.ascontiguousarray(coordinates), operations.astype(np.int32)


def predict(model, coordinates, operations, batch_size=8192):
    coordinates, operations = validate_batch(coordinates, operations)
    pieces = []
    for start in range(0, len(coordinates), batch_size):
        output = model(mx.array(coordinates[start:start + batch_size]), mx.array(operations[start:start + batch_size]))
        mx.eval(output)
        pieces.append(np.array(output))
    return np.concatenate(pieces) if pieces else np.empty(0, dtype=np.float32)
