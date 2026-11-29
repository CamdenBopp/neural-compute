"""Compose independently learned sine, decay, and multiplication operations."""

import argparse
import json
from pathlib import Path

import mlx.core as mx
import numpy as np

from experiment import environment, train
from primitives import compose, errors, load_model, make_model, predict, write_audio, write_image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=3000)
    parser.add_argument('--output', type=Path, default=Path(__file__).parent / 'artifacts')
    parser.add_argument('--load', action='store_true', help='Use saved primitive weights without training')
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    sine_path = args.output / 'compute.safetensors'
    if not sine_path.is_file():
        parser.error('Run experiment.py with the same --output first')
    sine = load_model(sine_path)
    mx.random.seed(args.seed)
    seconds = {}
    models = {}
    for name, inputs, low, high, target in [
        ('multiply', 2, -1, 1, lambda x: x[:, :1] * x[:, 1:]),
        ('decay', 1, 0, 1, lambda x: mx.exp(-6 * x)),
    ]:
        path = args.output / f'{name}.safetensors'
        if args.load:
            model = load_model(path, inputs)
        else:
            print(f'Training {name}', flush=True)
            model = make_model(inputs)
            seconds[name] = train(model, target, inputs=inputs, low=low, high=high, steps=args.steps)
            model.save_weights(str(path))
            model = load_model(path, inputs)
        models[name] = model
    multiply, decay = models['multiply'], models['decay']
    axis = np.linspace(-1, 1, 201)
    a, b = np.meshgrid(axis, axis)
    multiplication = errors(a * b, predict(multiply, np.stack([a, b], axis=-1), inputs=2))
    x = np.linspace(0, 1, 10001)
    exponential = errors(np.exp(-6 * x), predict(decay, x))
    sample_rate = 44100
    duration = 2
    t = np.arange(sample_rate * duration) / sample_rate
    elapsed = t / duration
    cases = []
    for frequency in [110, 440, 997]:
        for rate in [0.5, 2, 5]:
            # The analytic expression is used only as a measurement oracle.
            actual = compose(sine, decay, multiply, frequency * t, elapsed, rate)
            oracle = np.sin(2 * np.pi * frequency * t) * np.exp(-rate * elapsed)
            cases.append({'frequency_hz': frequency, 'decay_rate': rate, **errors(oracle, actual), 'zero_predictor_rmse': float(np.sqrt(np.mean(oracle ** 2)))})
            if frequency == 440 and rate == 5:
                write_audio(args.output / 'fading-tone.wav', actual)
    xx, yy = np.meshgrid(np.linspace(0, 8, 512), np.linspace(0, 8, 512))
    image = compose(sine, decay, multiply, xx + yy, yy / 8, 5)
    write_image(args.output / 'fading-pattern.png', image)
    image_errors = errors(np.sin(2 * np.pi * (xx + yy)) * np.exp(-5 * yy / 8), image)
    passed = all(m['rmse'] < 0.01 and m['max_absolute_error'] < 0.05 for m in [multiplication, exponential, image_errors, *cases])
    report = {
        'experiment': 'manual_composition_without_joint_training',
        'environment': environment(), 'seed': args.seed,
        'training_steps_per_new_primitive': None if args.load else args.steps,
        'training_seconds': seconds, 'multiply': multiplication, 'decay': exponential,
        'audio_cases': cases, 'image': image_errors, 'passed': bool(passed),
        'limits': 'Networks trained only on individual operations. Python selects and routes them, normalizes time, wraps phase and clips intermediate outputs to trained domains. This is compositional numerical reuse, not autonomous algorithm discovery or out-of-domain generalization.',
    }
    report_name = 'composition-reloaded-metrics.json' if args.load else 'composition-metrics.json'
    (args.output / report_name).write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    if not passed:
        raise SystemExit(f'Composition accuracy gate failed; see {report_name}')


if __name__ == '__main__':
    main()
