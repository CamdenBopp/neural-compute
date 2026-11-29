"""Domain-checked learned arithmetic, signal, image and noise operators."""

from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np

from primitives import load_model, oscillate, predict
from recurrent import LinearAccumulator, predict as predict_recurrent


def model_for(name):
    if name == 'addition':
        return nn.Linear(2, 1, bias=False)
    inputs = {'interpolation': 3, 'convolution': 6, 'normal_quantile': 1}[name]
    from primitives import make_model
    return make_model(inputs)


def bounded(values, low=-1, high=1):
    array = np.asarray(values, dtype=np.float32)
    if not np.all(np.isfinite(array)) or np.any((array < low) | (array > high)):
        raise ValueError(f'Values must be finite and inside [{low},{high}]')
    return array


class PrimitiveLibrary:
    def __init__(self, directory, base=None, integrator=None):
        directory = Path(directory)
        base = directory.parent if base is None else Path(base)
        self.models = {}
        for name in ['addition', 'interpolation', 'convolution', 'normal_quantile']:
            model = model_for(name)
            model.load_weights(str(directory / f'{name}.safetensors'))
            mx.eval(model.parameters())
            self.models[name] = model
        self.sine = load_model(base / 'compute.safetensors')
        self.multiply_model = load_model(base / 'multiply.safetensors', 2)
        self.integrator = None
        if integrator is not None:
            self.integrator = LinearAccumulator()
            self.integrator.load_weights(str(Path(integrator) / 'accumulator.safetensors'))

    def binary(self, model, a, b):
        a, b = np.broadcast_arrays(bounded(a), bounded(b))
        return predict(model, np.stack([a, b], axis=-1), inputs=2)

    def add(self, a, b):
        return self.binary(self.models['addition'], a, b)

    def multiply(self, a, b):
        return self.binary(self.multiply_model, a, b)

    def interpolate(self, a, b, fraction):
        a, b, fraction = np.broadcast_arrays(bounded(a), bounded(b), bounded(fraction, 0, 1))
        return predict(self.models['interpolation'], np.stack([a, b, 2 * fraction - 1], axis=-1), inputs=3)

    def convolve(self, signal, kernel):
        signal, kernel = bounded(signal), bounded(kernel)
        if signal.ndim != 1 or len(signal) < 3 or kernel.shape != (3,):
            raise ValueError('Require a 1D signal of at least three samples and a three-tap kernel')
        windows = np.lib.stride_tricks.sliding_window_view(signal, 3)
        features = np.concatenate([windows, np.broadcast_to(kernel, windows.shape)], axis=-1)
        return predict(self.models['convolution'], features, inputs=6)

    def normal_noise(self, uniform_latent):
        """Transform external uniform entropy into an approximate truncated normal.

        Input is uniform on [-1,1]; output approximates Phi^-1(.499*u+.5),
        truncated at the .001 and .999 quantiles. Entropy is not learned.
        """
        return 3.090232306167813 * predict(self.models['normal_quantile'], bounded(uniform_latent))

    def rotate(self, x, y, turns):
        x, y, turns = np.broadcast_arrays(bounded(x), bounded(y), np.asarray(turns, dtype=np.float64))
        if not np.all(np.isfinite(turns)):
            raise ValueError('Rotation turns must be finite')
        sine = np.clip(oscillate(self.sine, turns), -1, 1)
        cosine = np.clip(oscillate(self.sine, turns + 0.25), -1, 1)
        xc = np.clip(self.multiply(x, cosine), -1, 1)
        ys = np.clip(self.multiply(y, sine), -1, 1)
        xs = np.clip(self.multiply(x, sine), -1, 1)
        yc = np.clip(self.multiply(y, cosine), -1, 1)
        return self.add(xc, -ys), self.add(xs, yc)

    def sample_image(self, image, x, y):
        image = bounded(image)
        x, y = np.broadcast_arrays(np.asarray(x), np.asarray(y))
        if image.ndim != 2 or min(image.shape) < 2 or not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
            raise ValueError('Require a finite grayscale image and finite sample coordinates')
        inside = (np.abs(x) <= 1) & (np.abs(y) <= 1)
        xx = np.clip((x + 1) * (image.shape[1] - 1) / 2, 0, image.shape[1] - 1)
        yy = np.clip((y + 1) * (image.shape[0] - 1) / 2, 0, image.shape[0] - 1)
        left = np.minimum(np.floor(xx).astype(int), image.shape[1] - 2)
        top = np.minimum(np.floor(yy).astype(int), image.shape[0] - 2)
        fx, fy = xx - left, yy - top
        upper = np.clip(self.interpolate(image[top, left], image[top, left + 1], fx), -1, 1)
        lower = np.clip(self.interpolate(image[top + 1, left], image[top + 1, left + 1], fx), -1, 1)
        result = self.interpolate(upper, lower, fy)
        return np.where(inside, result, 0)

    def integrate(self, increments, chunk_size=128):
        increments = bounded(increments, -0.05, 0.05)
        if self.integrator is None or increments.ndim != 1 or not len(increments):
            raise ValueError('Load integrator weights and provide nonempty 1D increments')
        return predict_recurrent(self.integrator, increments[None, :], chunk_size=chunk_size)[0]
