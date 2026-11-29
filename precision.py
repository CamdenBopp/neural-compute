"""A high-precision learned operator profile with explicit architectural priors.

Univariate functions use fixed tanh features and learned linear readouts.
Multiplicative operators use learned bilinear weights. No analytic sine,
exponential, interpolation or convolution target is evaluated at inference.
"""

import json
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn

from operator_library import PrimitiveLibrary
from recurrent import LinearAccumulator
from routing import Executor


WIDTH = 256


class FeatureFunction(nn.Module):
    def __init__(self):
        super().__init__()
        self.features = nn.Linear(1, WIDTH)
        self.features.freeze()
        self.readout = nn.Linear(WIDTH, 1)

    def __call__(self, coordinates):
        return self.readout(mx.tanh(self.features(coordinates)))


class Multiplication(nn.Module):
    def __init__(self):
        super().__init__()
        self.cell = nn.Bilinear(1, 1, 1, bias=False)

    def __call__(self, values):
        return self.cell(values[..., :1], values[..., 1:2])


class Interpolation(nn.Module):
    def __init__(self):
        super().__init__()
        self.cell = nn.Bilinear(2, 2, 1, bias=False)

    def __call__(self, values):
        fraction = (values[..., 2:3] + 1) / 2
        right = mx.concatenate([mx.ones_like(fraction), fraction], axis=-1)
        return self.cell(values[..., :2], right)


class Convolution(nn.Module):
    def __init__(self):
        super().__init__()
        self.cell = nn.Bilinear(3, 3, 1, bias=False)

    def __call__(self, values):
        return self.cell(values[..., :3], values[..., 3:])


def model_for(name):
    if name in ['compute', 'decay', 'normal_quantile']:
        return FeatureFunction()
    if name == 'multiply':
        return Multiplication()
    if name == 'addition':
        return nn.Linear(2, 1, bias=False)
    if name == 'interpolation':
        return Interpolation()
    if name == 'convolution':
        return Convolution()
    if name == 'integrator':
        return LinearAccumulator()
    raise ValueError(f'Unknown structured operator {name}')


def load_operator(directory, name):
    directory = Path(directory)
    specification = json.loads((directory / 'profile.json').read_text())
    if specification['profile'] != 'fixed_features_and_bilinear' or specification['width'] != WIDTH or specification.get('version') != 1:
        raise ValueError('Unsupported structured profile architecture')
    model = model_for(name)
    model.load_weights(str(directory / f'{name}.safetensors'))
    mx.eval(model.parameters())
    return model


class StructuredExecutor(Executor):
    def __init__(self, directory):
        self.sine = load_operator(directory, 'compute')
        self.multiply = load_operator(directory, 'multiply')
        self.decay = load_operator(directory, 'decay')


class StructuredLibrary(PrimitiveLibrary):
    def __init__(self, directory):
        self.models = {name: load_operator(directory, name) for name in ['addition', 'interpolation', 'convolution', 'normal_quantile']}
        self.sine = load_operator(directory, 'compute')
        self.multiply_model = load_operator(directory, 'multiply')
        self.integrator = load_operator(directory, 'integrator')
