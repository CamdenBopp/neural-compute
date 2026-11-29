"""Fit supervised fixed-feature and bilinear operators without composite labels."""

import argparse
import hashlib
import json
import time
from pathlib import Path
from statistics import NormalDist

import mlx.core as mx
import numpy as np
from mlx.utils import tree_flatten

from experiment import environment
from precision import WIDTH, load_operator, model_for
from primitives import errors, predict


OPERATORS = ['compute', 'decay', 'multiply', 'addition', 'interpolation', 'convolution', 'normal_quantile', 'integrator']


def reference(name, coordinates):
    x = np.asarray(coordinates, dtype=np.float64)
    if name == 'compute':
        return np.sin(2 * np.pi * x[:, 0])
    if name == 'decay':
        return np.exp(-6 * x[:, 0])
    if name == 'multiply':
        return x[:, 0] * x[:, 1]
    if name in ['addition', 'integrator']:
        return x[:, 0] + x[:, 1]
    if name == 'interpolation':
        t = (x[:, 2] + 1) / 2
        return x[:, 0] * (1 - t) + x[:, 1] * t
    if name == 'convolution':
        return np.sum(x[:, :3] * x[:, 3:][:, ::-1], axis=-1)
    return np.array([NormalDist().inv_cdf(0.499 * float(value) + 0.5) for value in x[:, 0]]) / 3.090232306167813


def fit_function(name, seed, ridge):
    low, high = {'compute': (-0.5, 0.5), 'decay': (0, 1), 'normal_quantile': (-1, 1)}[name]
    rng = np.random.default_rng(seed)
    if name == 'normal_quantile':
        centers = np.cos(rng.uniform(0, np.pi, WIDTH))
        slopes = np.exp(rng.uniform(np.log(0.5), np.log(128), WIDTH)) * rng.choice([-1, 1], WIDTH)
        # Chebyshev-spaced labels cover the rapidly changing tail region.
        coordinates = np.sort(np.cos(np.linspace(0, np.pi, 8193))).astype(np.float32)[:, None]
    else:
        centers = rng.uniform(low, high, WIDTH)
        slopes = np.exp(rng.uniform(np.log(1 / (high - low)), np.log(32 / (high - low)), WIDTH)) * rng.choice([-1, 1], WIDTH)
        coordinates = np.linspace(low, high, 4097).astype(np.float32)[:, None]
    model = model_for(name)
    model.features.weight = mx.array(slopes[:, None].astype(np.float32))
    model.features.bias = mx.array((-slopes * centers).astype(np.float32))
    # Use the actual float32 MLX features, then solve the supervised readout in
    # float64. The saved network still evaluates entirely in float32.
    activations = np.array(mx.tanh(model.features(mx.array(coordinates)))).astype(np.float64)
    matrix = np.column_stack([activations, np.ones(len(activations))])
    u, singular, vt = np.linalg.svd(matrix, full_matrices=False)
    coefficients = vt.T @ ((singular / (singular ** 2 + ridge)) * (u.T @ reference(name, coordinates)))
    model.readout.weight = mx.array(coefficients[:-1][None, :].astype(np.float32))
    model.readout.bias = mx.array(coefficients[-1:].astype(np.float32))
    return model, {'training_samples': len(coordinates), 'fixed_parameters': 2 * WIDTH,
                   'fitted_parameters': WIDTH + 1, 'readout_coefficient_norm': float(np.linalg.norm(coefficients)),
                   'fit': 'ridge SVD on fixed float32 tanh activations', 'ridge': ridge}


def fit_arithmetic(name, seed):
    rng = np.random.default_rng(seed)
    inputs = {'multiply': 2, 'addition': 2, 'interpolation': 3, 'convolution': 6, 'integrator': 2}[name]
    x = rng.uniform(-1, 1, (4096, inputs))
    if name == 'integrator':
        x[:, 0] *= 0.8
        x[:, 1] *= 0.05
    if name in ['addition', 'integrator']:
        matrix = x
    elif name == 'multiply':
        matrix = (x[:, :1] * x[:, 1:2])
    elif name == 'interpolation':
        right = np.column_stack([np.ones(len(x)), (x[:, 2] + 1) / 2])
        matrix = (right[:, :, None] * x[:, None, :2]).reshape(len(x), -1)
    else:
        matrix = (x[:, 3:, None] * x[:, None, :3]).reshape(len(x), -1)
    coefficients = np.linalg.lstsq(matrix, reference(name, x), rcond=None)[0]
    model = model_for(name)
    if name == 'addition':
        model.weight = mx.array(coefficients[None, :].astype(np.float32))
    elif name == 'integrator':
        model.cell.weight = mx.array(coefficients[None, :].astype(np.float32))
    else:
        model.cell.weight = mx.array(coefficients.reshape(model.cell.weight.shape).astype(np.float32))
    return model, {'training_samples': len(x), 'fixed_parameters': 0,
                   'fitted_parameters': len(coefficients), 'learned_coefficients': coefficients.tolist(),
                   'fit': 'supervised least squares within a linear/bilinear architectural prior'}


def evaluate(model, name, seed):
    rng = np.random.default_rng(seed + 10000)
    if name in ['compute', 'decay', 'normal_quantile']:
        low, high = {'compute': (-0.5, 0.5), 'decay': (0, 1), 'normal_quantile': (-1, 1)}[name]
        x = np.r_[np.linspace(low, high, 10001), rng.uniform(low, high, 20000)][:, None]
        actual = predict(model, x[:, 0])
    else:
        inputs = {'multiply': 2, 'addition': 2, 'interpolation': 3, 'convolution': 6, 'integrator': 2}[name]
        x = rng.uniform(-1, 1, (30000, inputs))
        if name == 'integrator':
            x[:, 0] *= 0.8
            x[:, 1] *= 0.05
            actual = np.array(model.cell(mx.array(x.astype(np.float32))))[:, 0]
        else:
            actual = predict(model, x, inputs=inputs)
    metric = errors(reference(name, x), actual)
    if name == 'normal_quantile':
        ordered = predict(model, np.linspace(-1, 1, 20001))
        metric['minimum_dense_grid_increment'] = float(np.min(np.diff(ordered)))
    if name in ['compute', 'decay']:
        derivative = mx.grad(lambda values: mx.sum(model(values)))(mx.array(x[:5000].astype(np.float32)))
        target_derivative = 2 * np.pi * np.cos(2 * np.pi * x[:5000, 0]) if name == 'compute' else -6 * np.exp(-6 * x[:5000, 0])
        metric['derivative'] = errors(target_derivative, np.array(derivative)[:, 0])
    metric['parameters'] = sum(p.size for _, p in tree_flatten(model.parameters()))
    metric['trainable_readout_or_arithmetic_parameters'] = sum(p.size for _, p in tree_flatten(model.trainable_parameters()))
    return metric


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--ridge', type=float, default=1e-10)
    parser.add_argument('--quantile-ridge', type=float, default=1e-6)
    parser.add_argument('--output', type=Path, default=root / 'artifacts/precision')
    parser.add_argument('--load', action='store_true')
    args = parser.parse_args()
    if any(not np.isfinite(value) or value <= 0 for value in [args.ridge, args.quantile_ridge]):
        parser.error('Ridge penalties must be positive and finite')
    args.output.mkdir(parents=True, exist_ok=True)
    metadata = {'profile': 'fixed_features_and_bilinear', 'version': 1, 'width': WIDTH,
                'seed': args.seed, 'ridge': args.ridge, 'quantile_ridge': args.quantile_ridge,
                'limits': 'The feature map is fixed and arithmetic is explicitly bilinear/linear. Only readouts/arithmetic coefficients are fitted. This is a strong architectural-prior comparison, not algorithm discovery or a matched-training-budget MLP comparison.'}
    if args.load:
        saved = json.loads((args.output / 'profile.json').read_text())
        if saved != metadata:
            raise ValueError('Profile configuration differs from requested seed/ridge')
    else:
        (args.output / 'profile.json').write_text(json.dumps(metadata, indent=2) + '\n')
    results = {}
    for i, name in enumerate(OPERATORS):
        start = time.perf_counter()
        if args.load:
            model, fit = load_operator(args.output, name), None
        elif name in ['compute', 'decay', 'normal_quantile']:
            model, fit = fit_function(name, args.seed + i, args.quantile_ridge if name == 'normal_quantile' else args.ridge)
        else:
            model, fit = fit_arithmetic(name, args.seed + i)
        seconds = time.perf_counter() - start
        metric = evaluate(model, name, args.seed + i)
        path = args.output / f'{name}.safetensors'
        if not args.load:
            model.save_weights(str(path))
        restored = load_operator(args.output, name)
        if metric != evaluate(restored, name, args.seed + i):
            raise RuntimeError(f'Checkpoint reload changed {name} predictions')
        results[name] = {**metric, 'fit_seconds': seconds, 'fitting': fit,
                         'checkpoint_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        print(f'{name}: RMSE {metric["rmse"]:.9g}, maximum {metric["max_absolute_error"]:.9g}', flush=True)
    precise = all(r['rmse'] < 1e-6 and r['max_absolute_error'] < 1e-5 for name, r in results.items() if name != 'normal_quantile')
    quantile = results['normal_quantile']['rmse'] < 0.001 and results['normal_quantile']['max_absolute_error'] < 0.01 and results['normal_quantile']['minimum_dense_grid_increment'] >= -1e-6
    report = {'experiment': 'supervised_high_precision_operator_profile', 'environment': environment(),
              'configuration': metadata, 'results': results, 'precision_gates_passed': bool(precise and quantile),
              'limits': metadata['limits'] + ' Numeric references are used for fitting and evaluation only. Reported errors are sampled, not formal uniform bounds. Higher precision alone does not imply learned program selection.'}
    suffix = '-reloaded' if args.load else ''
    (args.output / f'precision-metrics{suffix}.json').write_text(json.dumps(report, indent=2) + '\n')
    if not report['precision_gates_passed']:
        raise SystemExit('Structured precision gate failed; inspect precision-metrics.json')


if __name__ == '__main__':
    main()
