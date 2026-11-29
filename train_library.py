"""Expand the learned primitive library; measure reuse in untrained compositions."""

import argparse
import hashlib
import itertools
import json
import math
import time
from pathlib import Path
from statistics import NormalDist

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from PIL import Image
from mlx.utils import tree_flatten

from experiment import environment
from operator_library import PrimitiveLibrary, model_for
from primitives import errors, oscillate, predict, write_audio, write_image


INPUTS = {'addition': 2, 'interpolation': 3, 'convolution': 6, 'normal_quantile': 1}


def label(name, x):
    if name == 'addition':
        return x[:, :1] + x[:, 1:2]
    if name == 'interpolation':
        t = (x[:, 2:3] + 1) / 2
        return x[:, :1] * (1 - t) + x[:, 1:2] * t
    if name == 'convolution':
        return mx.sum(x[:, :3] * x[:, 3:][:, ::-1], axis=-1, keepdims=True)
    return math.sqrt(2) * mx.erfinv(0.998 * x) / 3.090232306167813


def oracle(name, x):
    if name == 'addition':
        return x[:, 0] + x[:, 1]
    if name == 'interpolation':
        t = (x[:, 2] + 1) / 2
        return x[:, 0] * (1 - t) + x[:, 1] * t
    if name == 'convolution':
        return np.sum(x[:, :3] * x[:, 3:][:, ::-1], axis=-1)
    return np.array([NormalDist().inv_cdf(0.499 * float(u) + 0.5) for u in x[:, 0]]) / 3.090232306167813


def train(model, name, steps):
    optimizer = optim.Adam(learning_rate=0.003)

    def loss_fn(model, x, y):
        return mx.mean((model(x) - y) ** 2)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    start = time.perf_counter()
    for step in range(steps):
        optimizer.learning_rate = 0.00003 + 0.00297 * (1 + math.cos(math.pi * step / steps)) / 2
        x = mx.random.uniform(-1, 1, (512, INPUTS[name]))
        if name == 'normal_quantile':
            edges = mx.sign(x) * (1 - (1 - mx.abs(x)) ** 4)
            x = mx.where(mx.random.uniform(shape=x.shape) < 0.5, edges, x)
        else:
            # Include domain corners instead of judging them from interior data alone.
            x = mx.where(mx.random.uniform(shape=(512, 1)) < 0.1, mx.sign(x), x)
        loss, grads = loss_and_grad(model, x, label(name, x))
        optimizer.update(model, grads)
        mx.eval(model.parameters(), optimizer.state, loss)
        if step % 1000 == 0 or step == steps - 1:
            print(f'{name} step {step}: loss {loss.item():.8f}', flush=True)
    return time.perf_counter() - start


def bilinear_oracle(image, x, y):
    inside = (np.abs(x) <= 1) & (np.abs(y) <= 1)
    xx = np.clip((x + 1) * (image.shape[1] - 1) / 2, 0, image.shape[1] - 1)
    yy = np.clip((y + 1) * (image.shape[0] - 1) / 2, 0, image.shape[0] - 1)
    left = np.minimum(np.floor(xx).astype(int), image.shape[1] - 2)
    top = np.minimum(np.floor(yy).astype(int), image.shape[0] - 2)
    fx, fy = xx - left, yy - top
    upper = image[top, left] * (1 - fx) + image[top, left + 1] * fx
    lower = image[top + 1, left] * (1 - fx) + image[top + 1, left + 1] * fx
    return np.where(inside, upper * (1 - fy) + lower * fy, 0)


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=12000)
    parser.add_argument('--base', type=Path, default=root / 'artifacts')
    parser.add_argument('--integrator', type=Path, default=root / 'artifacts/recurrent-linear')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/library')
    parser.add_argument('--load', action='store_true')
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    args.output.mkdir(parents=True, exist_ok=True)
    mx.random.seed(args.seed)
    rng = np.random.default_rng(args.seed + 10000)
    metrics = {}
    for name, inputs in INPUTS.items():
        model = model_for(name)
        path = args.output / f'{name}.safetensors'
        if args.load:
            model.load_weights(str(path))
            seconds = None
        else:
            seconds = train(model, name, args.steps)
            model.save_weights(str(path))
        if name == 'normal_quantile':
            x = np.linspace(-1, 1, 10001)[:, None]
        else:
            corners = np.array(list(itertools.product([-1, 1], repeat=inputs)))
            x = np.concatenate([rng.uniform(-1, 1, (20000, inputs)), corners])
        actual = predict(model, x[:, 0] if inputs == 1 else x, inputs=inputs)
        restored = model_for(name)
        restored.load_weights(str(path))
        after = predict(restored, x[:, 0] if inputs == 1 else x, inputs=inputs)
        metrics[name] = {**errors(oracle(name, x), actual), 'training_seconds': seconds,
                         'parameters': sum(p.size for _, p in tree_flatten(model.parameters())),
                         'checkpoint_reload_max_error': float(np.max(np.abs(actual - after)))}
    library = PrimitiveLibrary(args.output, args.base, args.integrator)
    t = np.arange(44100) / 44100
    carrier = np.clip(oscillate(library.sine, t * 440), -1, 1)
    # A second use of the learned interpolator: half-rate audio resampling.
    positions = np.arange(22050) * 2 + 0.25
    left = np.floor(positions).astype(int)
    resampled = library.interpolate(carrier[left], carrier[left + 1], positions - left)
    write_audio(args.output / 'resampled-tone.wav', resampled, 22050)
    resampling_error = errors(carrier[left] * 0.75 + carrier[left + 1] * 0.25, resampled)
    uniform = rng.uniform(-1, 1, 44100)
    noise = library.normal_noise(uniform)
    write_audio(args.output / 'noise.wav', noise / 3.090232306167813)
    filtered = library.convolve(np.clip(noise / 3.090232306167813, -1, 1), [0.25, 0.5, 0.25])
    write_audio(args.output / 'filtered-noise.wav', filtered)
    convolution_error = errors(np.convolve(np.clip(noise / 3.090232306167813, -1, 1), [0.25, 0.5, 0.25], mode='valid'), filtered)
    rotation_x = rng.uniform(-1, 1, 20000)
    rotation_y = rng.uniform(-1, 1, 20000)
    turns = rng.uniform(-0.5, 0.5, 20000)
    rx, ry = library.rotate(rotation_x, rotation_y, turns)
    angle = 2 * np.pi * turns
    rotation_error = errors(np.stack([rotation_x * np.cos(angle) - rotation_y * np.sin(angle), rotation_x * np.sin(angle) + rotation_y * np.cos(angle)], axis=-1), np.stack([rx, ry], axis=-1))
    source = np.array(Image.open(args.base / 'pattern.png').convert('L'), dtype=np.float32) / 127.5 - 1
    grid_x, grid_y = np.meshgrid(np.linspace(-1, 1, 256), np.linspace(-1, 1, 256))
    sample_x, sample_y = library.rotate(grid_x, grid_y, 1 / 12)
    rotated = library.sample_image(source, sample_x, sample_y)
    write_image(args.output / 'rotated-pattern.png', rotated)
    angle = np.pi / 6
    exact_x, exact_y = grid_x * np.cos(angle) - grid_y * np.sin(angle), grid_x * np.sin(angle) + grid_y * np.cos(angle)
    image_error = errors(bilinear_oracle(source, exact_x, exact_y), rotated)
    increments = rng.uniform(-0.05, 0.05, 256).astype(np.float32)
    integral = library.integrate(increments)
    integration_error = errors(np.cumsum(increments.astype(np.float64)), integral)
    primitive_passed = all(m['rmse'] < 0.01 and m['max_absolute_error'] < 0.05 and m['checkpoint_reload_max_error'] == 0 for m in metrics.values())
    report = {
        'experiment': 'expanded_learned_primitive_library', 'environment': environment(),
        'seed': args.seed, 'steps_per_new_primitive': None if args.load else args.steps,
        'base_weights_sha256': {name: hashlib.sha256((args.base / f'{name}.safetensors').read_bytes()).hexdigest() for name in ['compute', 'multiply', 'decay']},
        'integrator_sha256': hashlib.sha256((args.integrator / 'accumulator.safetensors').read_bytes()).hexdigest(),
        'primitives': metrics, 'primitive_accuracy_passed': bool(primitive_passed),
        'untrained_compositions': {'audio_resampling': resampling_error, 'noise_filtering': convolution_error,
                                   'coordinate_rotation': rotation_error, 'rotated_bilinear_image': image_error,
                                   'streamed_integration': integration_error},
        'noise_statistics': {'mean': float(np.mean(noise)), 'standard_deviation': float(np.std(noise)),
                             'min': float(np.min(noise)), 'max': float(np.max(noise))},
        'limits': 'Addition has a two-weight linear architectural prior. New interpolation, three-tap convolution and truncated-normal quantile networks are trained separately. Rotation composes the original learned sine/multiply networks and learned addition; resampling uses learned interpolation. Array indexing, phase wrapping and coordinate scaling are software. Noise entropy comes from a conventional seeded uniform RNG; only its quantile transform is learned. Composition metrics, including image error, are exploratory and do not control primitive accuracy gates.',
    }
    suffix = '-reloaded' if args.load else ''
    (args.output / f'library-metrics{suffix}.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    if not primitive_passed:
        raise SystemExit('Expanded primitive accuracy gate failed; inspect library-metrics.json')


if __name__ == '__main__':
    main()
