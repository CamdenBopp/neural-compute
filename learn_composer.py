"""Test token-sequence inference on held-out operation combinations."""

import argparse
import itertools
import json
import time
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from mlx.utils import tree_flatten

from composer import ProgramComposer, execute_candidates, infer_programs, search_program
from experiment import environment
from primitives import errors
from routing import Executor


def program_split():
    forbidden = {(0, 2), (1, 0), (2, 1)}
    training, testing = [], []
    for length in [1, 2, 3]:
        for sequence in itertools.product(range(3), repeat=length):
            destination = testing if any(pair in forbidden for pair in zip(sequence, sequence[1:])) else training
            destination.append(sequence)
    return training, testing


def oracle_program(sequence, coordinates):
    value, second = coordinates[..., 0], coordinates[..., 1]
    for token in sequence:
        if token == 0:
            value = np.sin(np.pi * value)
        elif token == 1:
            value = value * second
        else:
            value = np.exp(-3 * (value + 1))
    return value


def task_batch(rng, programs, count, support):
    ids = rng.integers(0, len(programs), count)
    coordinates = rng.uniform(-1, 1, (count, support, 2))
    targets = np.empty((count, support))
    labels = np.zeros((count, 3), dtype=np.int32)
    lengths = np.empty(count, dtype=np.int32)
    for i, index in enumerate(ids):
        sequence = programs[index]
        lengths[i] = len(sequence)
        labels[i, :len(sequence)] = sequence
        targets[i] = oracle_program(sequence, coordinates[i])
    demonstrations = np.concatenate([coordinates, targets[..., None]], axis=-1).astype(np.float32)
    mask = np.arange(3)[None, :] < lengths[:, None]
    return demonstrations, lengths, labels, mask.astype(np.float32)


def train(model, programs, seed, steps):
    rng = np.random.default_rng(seed)
    optimizer = optim.Adam(learning_rate=0.001)

    def loss_fn(model, examples, lengths, labels, mask):
        logits = model(examples, lengths)
        return mx.sum(nn.losses.cross_entropy(logits, labels) * mask) / mx.sum(mask)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    start = time.perf_counter()
    for step in range(steps):
        data = task_batch(rng, programs, 128, [8, 16, 32][step % 3])
        loss, grads = loss_and_grad(model, *[mx.array(a) for a in data])
        optimizer.update(model, grads)
        mx.eval(model.parameters(), optimizer.state, loss)
        if step % 1000 == 0 or step == steps - 1:
            print(f'Composer step {step}: loss {loss.item():.6f}', flush=True)
    return time.perf_counter() - start


def evaluate(model, executor, training, testing, seed):
    rng = np.random.default_rng(seed + 10000)
    cases = []
    for split, programs in [('seen_sequences', training), ('held_out_sequences', testing)]:
        for sequence in programs:
            for replicate in range(8):
                support_x = rng.uniform(-1, 1, (16, 2)).astype(np.float32)
                support = np.column_stack([support_x, oracle_program(sequence, support_x)])
                predicted = infer_programs(model, support[None, ...], np.array([len(sequence)]))[0]
                searched, residual = search_program(executor, support, len(sequence))
                nearest, _ = search_program(executor, support, len(sequence), [s for s in training if len(s) == len(sequence)])
                query_x = rng.uniform(-1, 1, (512, 2)).astype(np.float32)
                expected = oracle_program(sequence, query_x)
                neural, enumeration, lookup, explicit = execute_candidates(executor, [predicted, searched, nearest, sequence], query_x)
                cases.append({
                    'split': split, 'sequence': list(sequence), 'replicate': replicate,
                    'predicted_sequence': list(predicted), 'searched_sequence': list(searched),
                    'search_support_rmse': residual,
                    'neural': errors(expected, neural), 'exhaustive_search': errors(expected, enumeration),
                    'nearest_seen_sequence': {'sequence': list(nearest), **errors(expected, lookup)},
                    'explicit_correct_sequence': errors(expected, explicit),
                    'neural_exact_tokens': predicted == sequence, 'search_exact_tokens': searched == sequence,
                })
    summary = {}
    for split in ['seen_sequences', 'held_out_sequences']:
        group = [c for c in cases if c['split'] == split]
        summary[split] = {
            'tasks': len(group),
            'neural_exact_sequence_accuracy': float(np.mean([c['neural_exact_tokens'] for c in group])),
            'search_exact_sequence_accuracy': float(np.mean([c['search_exact_tokens'] for c in group])),
            'mean_query_rmse': {method: float(np.mean([c[method]['rmse'] for c in group])) for method in ['neural', 'exhaustive_search', 'nearest_seen_sequence', 'explicit_correct_sequence']},
            'fraction_query_rmse_below_0_01': {method: float(np.mean([c[method]['rmse'] < 0.01 for c in group])) for method in ['neural', 'exhaustive_search', 'nearest_seen_sequence', 'explicit_correct_sequence']},
        }
    return cases, summary


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=6000)
    parser.add_argument('--primitives', type=Path, default=root / 'artifacts')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/composer')
    parser.add_argument('--load', action='store_true')
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    args.output.mkdir(parents=True, exist_ok=True)
    training, testing = program_split()
    mx.random.seed(args.seed)
    model = ProgramComposer()
    checkpoint = args.output / 'composer.safetensors'
    if args.load:
        model.load_weights(str(checkpoint))
        seconds = None
    else:
        seconds = train(model, training, args.seed, args.steps)
        model.save_weights(str(checkpoint))
    probe = task_batch(np.random.default_rng(12345), testing, 24, 16)
    before = np.array(model(mx.array(probe[0]), mx.array(probe[1])))
    restored = ProgramComposer()
    restored.load_weights(str(checkpoint))
    after = np.array(restored(mx.array(probe[0]), mx.array(probe[1])))
    if not np.array_equal(before, after):
        raise RuntimeError('Composer checkpoint reload changed logits')
    executor = Executor(args.primitives)
    cases, summary = evaluate(restored, executor, training, testing, args.seed)
    report = {
        'experiment': 'few_shot_operation_sequence_inference', 'environment': environment(),
        'seed': args.seed, 'steps': None if args.load else args.steps, 'training_seconds': seconds,
        'parameters': sum(p.size for _, p in tree_flatten(model.parameters())),
        'training_sequences': [list(s) for s in training], 'held_out_sequences': [list(s) for s in testing],
        'withheld_adjacent_pairs': [[0, 2], [1, 0], [2, 1]],
        'summary': summary, 'cases': cases, 'checkpoint_reload_max_error': 0.0,
        'limits': 'Caller supplies chain length (1..3) and grammar v <- op(v, original_y). Neural model learns token sequences from task demonstrations and supervised training-program labels. Test sequences containing withheld adjacent pairs never appear in training. Search is conventional exhaustive enumeration through frozen neural experts, not learned planning. Supports and queries are independent; all tasks remain within a three-operation closed grammar. Functional accuracy and exact-token accuracy are separate because approximate or nearly constant programs can be observationally ambiguous.',
    }
    suffix = '-reloaded' if args.load else ''
    (args.output / f'composer-metrics{suffix}.json').write_text(json.dumps(report, indent=2) + '\n')
    demo_rng = np.random.default_rng(args.seed + 30000)
    demo_x = demo_rng.uniform(-1, 1, (16, 2))
    demo_query = np.column_stack([np.linspace(-1, 1, 65), np.full(65, 0.37)])
    demo_sequence = testing[0]
    request = {'length': len(demo_sequence),
               'triples': np.column_stack([demo_x, oracle_program(demo_sequence, demo_x)]).tolist(),
               'coordinates': demo_query.tolist()}
    (args.output / 'example-task.json').write_text(json.dumps(request, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
