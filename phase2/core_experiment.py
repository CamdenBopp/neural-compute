"""Matched-label/near-matched-capacity tests of a reusable numerical core."""

import argparse
import json
import math
import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from mlx.utils import tree_flatten

from phase2.benchmark import evaluate_graphs, evaluate_numerical, graph_suite, numerical_sets
from phase2.common import finish_run, memory_report, new_run, timed_inference
from phase2.core import MODELS, OPERATIONS, native_values, predict


def batch(rng, count_per_operation=64, operations=(0, 1, 2, 3)):
    labels = np.repeat(np.array(operations, dtype=np.int32), count_per_operation)
    rng.shuffle(labels)
    coordinates = rng.uniform(-1, 1, (len(labels), 2)).astype(np.float32)
    x, labels_mx = mx.array(coordinates), mx.array(labels)
    target = mx.take_along_axis(native_values(x), labels_mx[:, None], axis=-1)[:, 0]
    return x, labels_mx, target


def train(model, seed, steps):
    rng = np.random.default_rng(seed)
    optimizer = optim.Adam(learning_rate=0.003)

    def loss_fn(model, x, operation, expected):
        return mx.mean((model(x, operation) - expected) ** 2)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    start = time.perf_counter()
    for step in range(steps):
        optimizer.learning_rate = 0.00003 + 0.00297 * (1 + math.cos(math.pi * step / steps)) / 2
        x, operation, expected = batch(rng)
        loss, gradients = loss_and_grad(model, x, operation, expected)
        optimizer.update(model, gradients)
        mx.eval(model.parameters(), optimizer.state, loss)
        if step % 1000 == 0 or step == steps - 1:
            print(f'step {step}: loss {loss.item():.9g}', flush=True)
    return time.perf_counter() - start


def gradient_alignment(model):
    coordinates = np.random.default_rng(2901).uniform(-1, 1, (256, 2)).astype(np.float32)

    def loss_fn(model, x, operation, expected):
        return mx.mean((model(x, operation) - expected) ** 2)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    gradients, norms = [], []
    for operation in range(4):
        x = mx.array(coordinates)
        labels = mx.full((len(x),), operation, dtype=mx.int32)
        expected = native_values(x)[:, operation]
        _, gradient = loss_and_grad(model, x, labels, expected)
        mx.eval(gradient)
        vector = np.concatenate([np.array(value).ravel().astype(np.float64) for _, value in tree_flatten(gradient)])
        gradients.append(vector)
        norms.append(float(np.linalg.norm(vector)))
    cosine = []
    for i in range(4):
        cosine.append([float(np.dot(gradients[i], gradients[j]) / (norms[i] * norms[j])) if norms[i] * norms[j] > 1e-20 else None for j in range(4)])
    return {'per_operation_gradient_norm': norms, 'cosine_matrix': cosine,
            'interpretation': 'Local final-checkpoint diagnostic only; negative alignment is not by itself proof of causal interference.'}


def retention(model, seed, steps=128):
    # Target-only updates provide a causal retention probe for other operations.
    before = evaluate_numerical(model, {'probe': numerical_sets()['interpolation_random']})['probe']
    rng = np.random.default_rng(seed + 40000)
    optimizer = optim.Adam(learning_rate=0.001)

    def loss_fn(model, x, operation, expected):
        return mx.mean((model(x, operation) - expected) ** 2)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    for _ in range(steps):
        x, labels, target = batch(rng, 64, operations=(0,))
        _, gradients = loss_and_grad(model, x, labels, target)
        optimizer.update(model, gradients)
        mx.eval(model.parameters(), optimizer.state)
    after = evaluate_numerical(model, {'probe': numerical_sets()['interpolation_random']})['probe']
    return {'target_operation': 0, 'new_examples': steps * 64, 'updates': steps,
            'before': before, 'after': after,
            'other_operation_rmse_deltas': {str(i): after[str(i)]['rmse'] - before[str(i)]['rmse'] for i in range(1, 4)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds', default='101,202,303')
    parser.add_argument('--steps', type=int, default=6000)
    parser.add_argument('--models', default=','.join(MODELS))
    args = parser.parse_args()
    seeds = [int(value) for value in args.seeds.split(',')]
    models = args.models.split(',')
    if args.steps < 1 or any(name not in MODELS for name in models) or len(set(seeds)) != len(seeds) or any(seed < 0 for seed in seeds):
        parser.error('Provide positive steps, distinct nonnegative seeds and valid model names')
    config = {'seeds': seeds, 'steps': args.steps, 'models': models,
              'operations': OPERATIONS, 'examples_per_operation_per_step': 64,
              'evaluation_seed': 1701, 'training_range': [-1, 1], 'extrapolation_shell': [-2, -1, 1, 2],
              'capacity_comparison': 'Independent/shared/MoE are within 5% total parameters; structured/native controls intentionally use smaller provided functional families.',
              'budget_comparison': 'Same single-operation label schedule and update count for trained models. Arithmetic/FLOP costs differ and wall time is reported.'}
    directory, provenance = new_run('shared_core', config)
    datasets = numerical_sets()
    graphs = graph_suite()
    graph_coordinates = np.random.default_rng(1702).uniform(-1, 1, (512, 2)).astype(np.float32)
    results = []
    for seed in seeds:
        for name in models:
            print(f'{name} seed {seed}: training/evaluating', flush=True)
            mx.clear_cache()
            mx.reset_peak_memory()
            mx.random.seed(seed)
            model = MODELS[name]()
            seconds = 0.0 if name == 'native_oracle' else train(model, seed, args.steps)
            checkpoint = directory / f'{name}-seed-{seed}.safetensors'
            if name != 'native_oracle':
                model.save_weights(str(checkpoint))
            numerical = evaluate_numerical(model, datasets)
            expression_results = evaluate_graphs(model, graphs, graph_coordinates)
            params = sum(value.size for _, value in tree_flatten(model.parameters()))
            timing_coordinates = mx.array(np.random.default_rng(1703).uniform(-1, 1, (8192, 2)).astype(np.float32))
            timing_operations = mx.array(np.tile(np.arange(4, dtype=np.int32), 2048))
            latency = timed_inference(model, timing_coordinates, timing_operations)
            routing = np.array(model.routing(mx.arange(4, dtype=mx.int32))).tolist() if hasattr(model, 'routing') else None
            alignment = gradient_alignment(model) if params else None
            before = predict(model, datasets['interpolation_random'], np.zeros(8192, dtype=np.int32))
            if name != 'native_oracle':
                restored = MODELS[name]()
                restored.load_weights(str(checkpoint))
                after = predict(restored, datasets['interpolation_random'], np.zeros(8192, dtype=np.int32))
                if not np.array_equal(before, after):
                    raise RuntimeError('Checkpoint reload changed predictions')
                retention_results = retention(restored, seed)
                del restored
            else:
                retention_results = None
            memory = memory_report()
            row = {'model': name, 'seed': seed, 'parameters': params, 'training_seconds': seconds,
                   'training_labels': 0 if name == 'native_oracle' else args.steps * 256,
                   'numerical': numerical, 'expressions': expression_results,
                   'latency_seconds_per_8192_queries': latency, 'memory': memory,
                   'routing_probabilities_by_operation': routing, 'gradient_alignment': alignment,
                   'target_only_retention_probe': retention_results, 'checkpoint_reload_equal': True}
            results.append(row)
            (directory / f'{name}-seed-{seed}.json').write_text(json.dumps(row, indent=2) + '\n')
            print(f'{name} seed {seed}: {params} parameters, {seconds:.1f}s training, {latency * 1000:.3f}ms/8192', flush=True)
            del model
    native_checks = [row for row in results if row['model'] == 'native_oracle']
    reference_sanity = all(value['max_absolute_error'] is not None and value['max_absolute_error'] < 1e-4 for row in native_checks for group in row['numerical'].values() for value in group.values()) if native_checks else None
    memory_pass = all(row['memory']['mlx_peak_bytes'] < 2 * 1024 ** 3 for row in results)
    report = {'configuration': config, 'results': results, 'native_reference_sanity_passed': reference_sanity,
              'mlx_memory_under_2_gib': memory_pass,
              'limits': 'All operation codes and expression topologies are supplied. This tests shared execution, precision/interference and retention, not autonomous composition. Test sets use a disjoint RNG and all expression structures are absent from single-operation training. Extrapolation is evaluated without clipping/wrapping. Native math is a provided reference/control; learning need not outperform it. Operation-transfer adaptation and cross-modal transfer require separate studies and are not established by this run.'}
    path = finish_run(directory, provenance, report)
    print(f'Report: {path}', flush=True)
    if reference_sanity is False or not memory_pass:
        raise SystemExit('Reference or memory sanity check failed; scientific model results remain preserved')


if __name__ == '__main__':
    main()
