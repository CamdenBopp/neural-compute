"""Network inference and media adapters. No analytic sine/exp at inference."""

import wave
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from PIL import Image


def make_model(inputs=1):
    return nn.Sequential(
        nn.Linear(inputs, 64), nn.Tanh(),
        nn.Linear(64, 64), nn.Tanh(), nn.Linear(64, 1),
    )


def predict(model, coordinates, inputs=1, batch_size=8192):
    coordinates = np.asarray(coordinates)
    shape = coordinates.shape if inputs == 1 else coordinates.shape[:-1]
    rows = coordinates.reshape(-1, inputs)
    values = []
    for start in range(0, len(rows), batch_size):
        output = model(mx.array(rows[start:start + batch_size], dtype=mx.float32))
        mx.eval(output)
        values.append(np.array(output).ravel())
    return np.concatenate(values).reshape(shape) if values else np.empty(shape)


def oscillate(model, phase):
    phase = np.asarray(phase, dtype=np.float64)
    return predict(model, (phase + 0.5) % 1.0 - 0.5)


def compose(sine, decay, multiply, phase, elapsed, rate):
    """Manually route three independently trained networks; no joint training.

    elapsed is normalized to [0, 1]; rate must be in [0, 6]. Clipping keeps
    approximate outputs inside multiplication's trained domain [-1, 1]^2.
    """
    carrier = np.clip(oscillate(sine, phase), -1, 1)
    envelope = np.clip(predict(decay, np.asarray(elapsed) * rate / 6), 0, 1)
    carrier, envelope = np.broadcast_arrays(carrier, envelope)
    return predict(multiply, np.stack([carrier, envelope], axis=-1), inputs=2)


def write_audio(path, samples, sample_rate=44100):
    pcm = (np.clip(samples, -1, 1) * 8191).astype('<i2')
    with wave.open(str(path), 'wb') as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(sample_rate)
        stream.writeframes(pcm.tobytes())


def write_image(path, values):
    pixels = (np.clip((values + 1) / 2, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(pixels).save(path)


def errors(expected, actual):
    residual = np.asarray(actual, dtype=np.float64) - expected
    if not np.all(np.isfinite(residual)):
        raise ValueError('Nonfinite model output')
    return {
        'rmse': float(np.sqrt(np.mean(residual ** 2))),
        'max_absolute_error': float(np.max(np.abs(residual))),
    }


def load_model(path, inputs=1):
    model = make_model(inputs)
    model.load_weights(str(Path(path)))
    mx.eval(model.parameters())
    return model
