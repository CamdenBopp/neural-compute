"""Test auxiliary instruction-state supervision against matched controls."""

import argparse
import gzip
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
from machine_ablation import SCALE, evaluate, load_corpus, training_batch
from machine_model import TraceRegressor


def load_trace_targets(corpus, path):
    names = {record['name']: i for i, record in enumerate(corpus['programs'])}
    targets = np.zeros((len(names), 32, 8, 3), dtype=np.float32)
    masks = np.zeros_like(targets)
    seen = set()
    with gzip.open(path, 'rt') as source:
        for line in source:
            record = json.loads(line)
            program, x = names[record['program']], record['input']
            if (program, x) in seen:
                raise ValueError('Duplicate program/input trace')
            seen.add((program, x))
            states = [s['x0_to_x15'] for s in record['states_before_instructions']]
            states.append(record['final_x0_to_x15'])
            if len(states) > 8:
                raise ValueError('Trace exceeds auxiliary decoder length')
            values = np.array(states, dtype=np.uint64)[:, [0, 8, 9]] & np.uint64(0xffffffff)
            signed = values.astype(np.int64)
            signed[signed >= 0x80000000] -= 0x100000000
            targets[program, x, :len(states)] = signed / SCALE
            masks[program, x, :len(states)] = 1
    if len(seen) != len(names) * 32:
        raise ValueError('Missing instruction-state targets')
    return targets, masks


def train(model, seed, steps, programs, codes, outputs, traces, masks, variant):
    rng = np.random.default_rng(seed)
    control_rng = np.random.default_rng(seed + 30000)
    optimizer = optim.Adam(learning_rate=0.001)
    weight = 0.0 if variant == 'output-only' else 0.1

    def loss_fn(model, support, code, query, expected, state_target, state_mask):
        predicted, states = model.with_trace(support, code, query)
        primary = mx.mean((predicted - expected) ** 2)
        auxiliary = mx.sum((states - state_target) ** 2 * state_mask) / mx.sum(state_mask)
        return primary + weight * auxiliary

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    start = time.perf_counter()
    for step in range(steps):
        batch, tasks, queries = training_batch(rng, programs, codes, outputs, 'code-and-io', return_indices=True)
        trace_tasks = control_rng.choice(programs, len(tasks)) if variant == 'shuffled-traces' else tasks
        state_targets, state_masks = traces[trace_tasks, queries], masks[trace_tasks, queries]
        loss, grads = loss_and_grad(model, *[mx.array(a) for a in (*batch, state_targets, state_masks)])
        optimizer.update(model, grads)
        mx.eval(model.parameters(), optimizer.state, loss)
        if step % 1000 == 0 or step == steps - 1:
            print(f'{variant} step {step}: combined loss {loss.item():.8f}', flush=True)
    return time.perf_counter() - start


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, default=root / 'artifacts/machine-code/corpus.json')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/trace-ablation')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=5000)
    parser.add_argument('--load', action='store_true')
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    corpus, codes, outputs, training, testing = load_corpus(args.corpus)
    trace_path = args.corpus.parent / 'execution-traces.jsonl.gz'
    traces, masks = load_trace_targets(corpus, trace_path)
    args.output.mkdir(parents=True, exist_ok=True)
    results = {}
    for variant in ['output-only', 'trace-supervised', 'shuffled-traces']:
        mx.random.seed(args.seed)
        model = TraceRegressor()
        checkpoint = args.output / f'{variant}.safetensors'
        if args.load:
            model.load_weights(str(checkpoint))
            seconds = None
        else:
            seconds = train(model, args.seed, args.steps, training, codes, outputs, traces, masks, variant)
            model.save_weights(str(checkpoint))
        metrics, data, before = evaluate(model, testing, codes, outputs, corpus['programs'], 'code-and-io', np.arange(1, 32, 2))
        restored = TraceRegressor()
        restored.load_weights(str(checkpoint))
        after = np.array(restored(*[mx.array(a) for a in data]))
        if not np.array_equal(before, after):
            raise RuntimeError('Reload changed final-output predictions')
        results[variant] = {
            'held_out_programs_odd_inputs': metrics, 'training_seconds': seconds,
            'parameters': sum(p.size for _, p in tree_flatten(model.parameters())),
            'checkpoint_reload_max_error': float(np.max(np.abs(before - after))),
        }
    baseline = results['output-only']['held_out_programs_odd_inputs']['normalized']['rmse']
    traced = results['trace-supervised']['held_out_programs_odd_inputs']['normalized']['rmse']
    report = {
        'experiment': 'auxiliary_native_instruction_state_supervision', 'environment': environment(),
        'seed': args.seed, 'steps_per_variant': None if args.load else args.steps,
        'auxiliary_weight': 0.1, 'trace_registers': ['w0', 'w8', 'w9'],
        'trace_positions': 'Up to eight pre-instruction/final states; padding excluded from loss',
        'corpus_sha256': hashlib.sha256(args.corpus.read_bytes()).hexdigest(),
        'trace_sha256': hashlib.sha256(trace_path.read_bytes()).hexdigest(),
        'results': results, 'trace_to_output_only_rmse_ratio': traced / baseline if baseline else None,
        'trace_supervision_helped_this_run': bool(traced < baseline),
        'limits': 'All variants share code+I/O inputs, initialization, primary examples, architecture and step count. Only the auxiliary loss changes; the shuffled control draws state targets from other training programs. Held-out program traces and odd-input traces are never training targets. Trace heads are unnecessary for final-output inference. This is a bounded compiler-specific experiment, not a universal neural execution engine.',
    }
    suffix = '-reloaded' if args.load else ''
    (args.output / f'trace-metrics{suffix}.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'seed': args.seed, 'held_out_rmse': {v: r['held_out_programs_odd_inputs']['normalized']['rmse'] for v, r in results.items()}, 'trace_supervision_helped_this_run': report['trace_supervision_helped_this_run']}, indent=2))


if __name__ == '__main__':
    main()
