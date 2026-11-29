"""Compare code+I/O, I/O-only and code-only on held-out compiled functions.

The same architecture, initialization, minibatches and step budget are used in
all three variants. Disabled modalities are constant-masked at the input.
"""

import argparse
import hashlib
import json
import time
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from mlx.utils import tree_flatten

from experiment import environment
from machine_model import MachineRegressor
from primitives import errors


SCALE = 6000.0  # One fixed scale, independent of program/split/modality.


def load_corpus(path):
    corpus = json.loads(path.read_text())
    if not corpus['all_native_emulator_oracle_agree']:
        raise ValueError('Corpus has not passed native/emulator verification')
    records = corpus['programs']
    codes = np.zeros((len(records), 64), dtype=np.int32)
    for i, record in enumerate(records):
        raw = np.frombuffer(bytes.fromhex(record['machine_code_hex']), dtype=np.uint8)
        if len(raw) > 64:
            raise ValueError('Machine code exceeds model token capacity')
        codes[i, :len(raw)] = raw.astype(np.int32) + 1  # Zero reserved for padding/masking.
    outputs = np.array([r['outputs'] for r in records], dtype=np.float32) / SCALE
    training = np.array([i for i, r in enumerate(records) if r['split'] == 'train'])
    testing = np.array([i for i, r in enumerate(records) if r['split'] == 'test'])
    if not len(training) or not len(testing):
        raise ValueError('Need nonempty training and held-out program sets')
    train_groups = {(records[i]['a'], records[i]['b']) for i in training}
    test_groups = {(records[i]['a'], records[i]['b']) for i in testing}
    if train_groups & test_groups:
        raise ValueError('Coefficient pair leaked between training and test')
    return corpus, codes, outputs, training, testing


def mask_inputs(support, codes, variant):
    if variant == 'io-only':
        codes = np.zeros_like(codes)
    elif variant == 'code-only':
        support = np.zeros_like(support)
    elif variant != 'code-and-io':
        raise ValueError(variant)
    return support, codes


def training_batch(rng, programs, codes, outputs, variant, batch_size=128, return_indices=False):
    tasks = rng.choice(programs, batch_size)
    # Each row samples five distinct EVEN input coordinates: four demonstrations
    # and one query. Odd coordinates are never used by training or its supports.
    positions = np.argsort(rng.random((batch_size, 16)), axis=1)[:, :5] * 2
    support_x, query_x = positions[:, :4], positions[:, 4]
    support_y = outputs[tasks[:, None], support_x]
    support = np.stack([support_x / 31, support_y], axis=-1).astype(np.float32)
    support, code = mask_inputs(support, codes[tasks], variant)
    query = query_x[:, None].astype(np.float32) / 31
    targets = outputs[tasks, query_x]
    batch = (support, code, query, targets)
    return (batch, tasks, query_x) if return_indices else batch


def train(model, seed, steps, programs, codes, outputs, variant):
    optimizer = optim.Adam(learning_rate=0.001)
    rng = np.random.default_rng(seed)

    def loss_fn(model, support, code, query, targets):
        return mx.mean((model(support, code, query) - targets) ** 2)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    start = time.perf_counter()
    for step in range(steps):
        data = training_batch(rng, programs, codes, outputs, variant)
        loss, grads = loss_and_grad(model, *[mx.array(a) for a in data])
        optimizer.update(model, grads)
        mx.eval(model.parameters(), optimizer.state, loss)
        if step % 1000 == 0 or step == steps - 1:
            print(f'{variant} step {step:4d}: loss {loss.item():.8f}', flush=True)
    return time.perf_counter() - start


def evaluate(model, programs, codes, outputs, records, variant, queries):
    support_x = np.array([0, 8, 16, 24])
    task_ids = np.repeat(programs, len(queries))
    query_x = np.tile(queries, len(programs))
    support_y = outputs[task_ids[:, None], support_x[None, :]]
    support = np.stack([np.broadcast_to(support_x / 31, support_y.shape), support_y], axis=-1).astype(np.float32)
    support, code = mask_inputs(support, codes[task_ids], variant)
    query = query_x[:, None].astype(np.float32) / 31
    expected = outputs[task_ids, query_x]
    predicted = model(mx.array(support), mx.array(code), mx.array(query))
    mx.eval(predicted)
    actual = np.array(predicted)
    families = {}
    for power in [1, 2]:
        mask = np.array([records[i]['power'] == power for i in task_ids])
        families[str(power)] = {
            'normalized': errors(expected[mask], actual[mask]),
            'integer_units': errors(expected[mask] * SCALE, actual[mask] * SCALE),
        }
    return {
        'programs': len(programs), 'queries_per_program': len(queries),
        'normalized': errors(expected, actual),
        'integer_units': errors(expected * SCALE, actual * SCALE),
        'zero_predictor_rmse_normalized': float(np.sqrt(np.mean(expected ** 2))),
        'families_by_polynomial_power': families,
    }, (support, code, query), actual


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, default=root / 'artifacts/machine-code/corpus.json')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/machine-ablation')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=5000)
    parser.add_argument('--load', action='store_true')
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    corpus, codes, outputs, training, testing = load_corpus(args.corpus)
    args.output.mkdir(parents=True, exist_ok=True)
    results = {}
    for variant in ['io-only', 'code-only', 'code-and-io']:
        mx.random.seed(args.seed)  # Identical parameter initialization across variants.
        model = MachineRegressor()
        path = args.output / f'{variant}.safetensors'
        if args.load:
            model.load_weights(str(path))
            seconds = None
        else:
            seconds = train(model, args.seed, args.steps, training, codes, outputs, variant)
            model.save_weights(str(path))
        mx.eval(model.parameters())
        evaluations = {}
        for split, programs in [('seen_programs', training), ('held_out_programs', testing)]:
            for coordinate_split, queries in [('even_inputs', np.array([2, 4, 6, 10, 12, 14, 18, 20, 22, 26, 28, 30])), ('odd_inputs', np.arange(1, 32, 2))]:
                key = f'{split}_{coordinate_split}'
                metrics, data, before = evaluate(model, programs, codes, outputs, corpus['programs'], variant, queries)
                evaluations[key] = metrics
        restored = MachineRegressor()
        restored.load_weights(str(path))
        after = np.array(restored(*[mx.array(a) for a in data]))
        reload_error = float(np.max(np.abs(before - after)))
        if reload_error != 0:
            raise RuntimeError('Checkpoint reload changed predictions')
        results[variant] = {'evaluations': evaluations, 'training_seconds': seconds,
                            'parameters': sum(p.size for _, p in tree_flatten(model.parameters())),
                            'checkpoint_reload_max_error': reload_error}
    baseline = results['io-only']['evaluations']['held_out_programs_odd_inputs']['normalized']['rmse']
    combined = results['code-and-io']['evaluations']['held_out_programs_odd_inputs']['normalized']['rmse']
    report = {
        'experiment': 'matched_machine_code_conditioning_ablation', 'environment': environment(),
        'seed': args.seed, 'steps_per_variant': None if args.load else args.steps,
        'minibatch_size': 128, 'support_examples': 4,
        'training_program_names': [corpus['programs'][i]['name'] for i in training],
        'held_out_program_names': [corpus['programs'][i]['name'] for i in testing],
        'training_coordinate_values': list(range(0, 32, 2)),
        'corpus_sha256': hashlib.sha256(args.corpus.read_bytes()).hexdigest(),
        'output_normalization': SCALE, 'results': results,
        'code_and_io_to_io_only_rmse_ratio': combined / baseline if baseline else None,
        'machine_code_helped_this_run': bool(combined < baseline),
        'limits': 'Raw bytes condition a regressor on a small compiler-specific affine/quadratic corpus. All variants have identical parameter counts, initialization, sample schedule and optimizer budget; inactive modalities are zero-masked. I/O supports are provided for held-out programs, so this is few-shot task adaptation, not zero-shot whole-program generalization. Intermediate traces are collected and verified but not used as supervision here. No instruction emulation or exact integer arithmetic is claimed during neural inference.',
    }
    suffix = '-reloaded' if args.load else ''
    (args.output / f'ablation-metrics{suffix}.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({
        'seed': args.seed,
        'held_out_program_odd_input_rmse': {v: r['evaluations']['held_out_programs_odd_inputs']['normalized']['rmse'] for v, r in results.items()},
        'machine_code_helped_this_run': report['machine_code_helped_this_run'],
    }, indent=2))


if __name__ == '__main__':
    main()
