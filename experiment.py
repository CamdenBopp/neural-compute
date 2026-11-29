"""Train a reusable sine primitive, then render audio and an image."""

import argparse
import json
import math
import platform
import time
from importlib.metadata import version
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from mlx.utils import tree_flatten

from primitives import errors, load_model, make_model, oscillate, write_audio, write_image


def train(model, target, *, inputs=1, low=-0.5, high=0.5, steps=3000):
    optimizer = optim.Adam(learning_rate=0.003)

    def loss_fn(model, x, y):
        return mx.mean((model(x) - y) ** 2)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    start = time.perf_counter()
    for step in range(steps):
        x = mx.random.uniform(low=low, high=high, shape=(512, inputs))
        loss, grads = loss_and_grad(model, x, target(x))
        optimizer.update(model, grads)
        mx.eval(model.parameters(), optimizer.state, loss)
        if step % 500 == 0 or step == steps - 1:
            print(f'Step {step:4d}: loss {loss.item():.8f}', flush=True)
    return time.perf_counter() - start


def environment():
    return {
        'python': platform.python_version(), 'platform': platform.platform(),
        'mlx': version('mlx'), 'numpy': version('numpy'), 'pillow': version('pillow'),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=3000)
    parser.add_argument('--output', type=Path, default=Path(__file__).parent / 'artifacts')
    parser.add_argument('--checkpoint', type=Path, help='Render/evaluate saved weights without training')
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    args.output.mkdir(parents=True, exist_ok=True)
    mx.random.seed(args.seed)
    model = make_model()
    grid = np.linspace(-0.5, 0.5, 10001)
    expected = np.sin(2 * np.pi * grid)
    initial = errors(expected, oscillate(model, grid))
    if args.checkpoint:
        model = load_model(args.checkpoint)
        seconds = 0.0
    else:
        seconds = train(model, lambda x: mx.sin(2 * math.pi * x), steps=args.steps)
    checkpoint = args.output / 'compute.safetensors'
    model.save_weights(str(checkpoint))
    restored = load_model(checkpoint)
    actual = oscillate(restored, grid)
    reload_error = float(np.max(np.abs(actual - oscillate(model, grid))))
    accuracy = errors(expected, actual)
    seam = float(abs(oscillate(restored, 0.5 - 1e-7) - oscillate(restored, -0.5)))
    sample_rate = 44100
    t = np.arange(sample_rate * 2) / sample_rate
    audio = oscillate(restored, t * 440)
    write_audio(args.output / 'tone.wav', audio)
    axis = np.linspace(0, 8, 512)
    xx, yy = np.meshgrid(axis, axis)
    write_image(args.output / 'pattern.png', oscillate(restored, xx + yy))
    spectrum = np.abs(np.fft.rfft(audio))
    peak = float(np.fft.rfftfreq(len(audio), 1 / sample_rate)[np.argmax(spectrum[1:]) + 1])
    passed = accuracy['rmse'] < 0.01 and accuracy['max_absolute_error'] < 0.05 and seam < 0.05 and reload_error == 0 and abs(peak - 440) <= 0.5
    report = {
        'experiment': 'sine', 'environment': environment(), 'seed': args.seed,
        'training_steps': None if args.checkpoint else args.steps,
        'source_checkpoint': str(args.checkpoint) if args.checkpoint else None,
        'parameters': sum(p.size for _, p in tree_flatten(model.parameters())),
        'training_seconds': seconds, 'random_initialization': initial,
        'held_out_grid': accuracy, 'periodic_seam_jump': seam,
        'checkpoint_reload_max_error': reload_error, 'audio_peak_hz': peak,
        'audio_reference': errors(np.sin(2 * np.pi * t * 440), audio),
        'passed': bool(passed),
        'limits': 'Phase wrapping and media coordinates are supplied by Python. This tests interpolation and reuse, not learned periodic extrapolation or modality understanding.',
    }
    (args.output / 'metrics.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    if not passed:
        raise SystemExit('Accuracy gate failed; see metrics.json')


if __name__ == '__main__':
    main()
