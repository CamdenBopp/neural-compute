"""Held-out-operation adaptation with fresh and total-budget controls."""

import argparse
import json
import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from phase2.benchmark import evaluate_numerical, numerical_sets
from phase2.common import finish_run, memory_report, new_run
from phase2.core import MODELS
from phase2.core_experiment import batch


def updates(model, rng, operations, count_per_operation, steps, optimizer=None):
    optimizer = optim.Adam(learning_rate=0.001) if optimizer is None else optimizer

    def loss_fn(model, coordinates, labels, target):
        return mx.mean((model(coordinates, labels) - target) ** 2)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    for _ in range(steps):
        coordinates, labels, target = batch(rng, count_per_operation, operations)
        _, gradient = loss_and_grad(model, coordinates, labels, target)
        optimizer.update(model, gradient)
        mx.eval(model.parameters(), optimizer.state)
    return optimizer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds', default='101,202,303')
    parser.add_argument('--models', default='independent_mlp,shared_mlp,soft_moe')
    parser.add_argument('--targets', default='0,2', help='Default: mean addition and sine')
    parser.add_argument('--pretraining-steps', type=int, default=1200)
    args = parser.parse_args()
    seeds = [int(s) for s in args.seeds.split(',')]
    models = args.models.split(',')
    targets = [int(s) for s in args.targets.split(',')]
    if args.pretraining_steps < 1 or any(name not in MODELS or name == 'native_oracle' for name in models) or any(target not in range(4) for target in targets):
        parser.error('Provide valid trained models, targets 0..3 and positive pretraining steps')
    milestones = [0, 1, 4, 16, 64, 256]
    config = {'seeds': seeds, 'models': models, 'targets': targets, 'pretraining_steps': args.pretraining_steps,
              'adaptation_milestones': milestones, 'target_examples_per_adaptation_step': 64,
              'protocols': {
                  'other_operation_pretraining': '192 other-operation labels per step, then target-only adaptation',
                  'fresh': 'No pretraining, same target-only adaptation batches and updates',
                  'total_budget_target_only': '192 target labels per pretraining step, then the same target adaptation'},
              'optimizer_control': 'Adam moments reset before adaptation for all protocols. Adaptation inputs are identical across protocols.',
              'interpretation': 'Warm versus fresh measures target-sample efficiency, not equal total compute. The target-only control matches total pretraining label/update budgets but uses more target labels.'}
    directory, provenance = new_run('operation_transfer', config)
    datasets = numerical_sets()
    rows = []
    start = time.perf_counter()
    for seed in seeds:
        for target in targets:
            for name in models:
                for protocol in config['protocols']:
                    print(name, seed, target, protocol, flush=True)
                    mx.random.seed(seed)
                    model = MODELS[name]()
                    if protocol == 'other_operation_pretraining':
                        updates(model, np.random.default_rng(seed + 50000 + target), tuple(i for i in range(4) if i != target), 64, args.pretraining_steps)
                    elif protocol == 'total_budget_target_only':
                        updates(model, np.random.default_rng(seed + 50000 + target), (target,), 192, args.pretraining_steps)
                    pretrain_checkpoint = directory / f'{name}-{seed}-target-{target}-{protocol}-before-adaptation.safetensors'
                    model.save_weights(str(pretrain_checkpoint))
                    optimizer = optim.Adam(learning_rate=0.001)
                    rng = np.random.default_rng(seed + 60000 + target)
                    curves, previous = [], 0
                    for milestone in milestones:
                        optimizer = updates(model, rng, (target,), 64, milestone - previous, optimizer)
                        evaluation = evaluate_numerical(model, datasets)
                        curves.append({'adaptation_updates': milestone, 'target_adaptation_labels': milestone * 64,
                                       'target_interpolation': evaluation['interpolation_random'][str(target)],
                                       'target_range_extrapolation': evaluation['range_extrapolation'][str(target)],
                                       'all_operation_interpolation': evaluation['interpolation_random']})
                        previous = milestone
                    checkpoint = directory / f'{name}-{seed}-target-{target}-{protocol}-final.safetensors'
                    model.save_weights(str(checkpoint))
                    row = {'model': name, 'seed': seed, 'target': target, 'protocol': protocol,
                           'pretraining_labels': 0 if protocol == 'fresh' else args.pretraining_steps * 192,
                           'curves': curves, 'memory': memory_report()}
                    rows.append(row)
                    (directory / f'{name}-{seed}-target-{target}-{protocol}.json').write_text(json.dumps(row, indent=2) + '\n')
    independent_controls = []
    for seed in seeds:
        for target in targets:
            group = [r for r in rows if r['model'] == 'independent_mlp' and r['seed'] == seed and r['target'] == target]
            warm = next((r for r in group if r['protocol'] == 'other_operation_pretraining'), None)
            fresh = next((r for r in group if r['protocol'] == 'fresh'), None)
            if warm and fresh:
                same = all(a['target_interpolation'] == b['target_interpolation'] for a, b in zip(warm['curves'], fresh['curves']))
                independent_controls.append({'seed': seed, 'target': target, 'warm_and_fresh_target_curves_identical': same})
    report = {'configuration': config, 'seconds': time.perf_counter() - start, 'results': rows,
              'independent_no_transfer_controls': independent_controls,
              'limits': 'Only two target operations are studied by default. This is cross-operation transfer, not cross-modal transfer. Other-operation pretraining contains no target labels, although analytic target functions exist in benchmark software. No target adaptation examples occur in evaluation. All weights, including shared trunks and gates, may adapt; retention is separately visible in per-operation curves.'}
    path = finish_run(directory, provenance, report)
    print(f'Report: {path}', flush=True)
    if any(not control['warm_and_fresh_target_curves_identical'] for control in independent_controls):
        raise SystemExit('Independent-expert negative transfer control failed')


if __name__ == '__main__':
    main()
