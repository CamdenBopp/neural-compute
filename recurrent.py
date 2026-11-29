"""Learn persistent running-sum state and measure length extrapolation."""

import argparse
import json
import time
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from mlx.utils import tree_flatten

from experiment import environment
from primitives import errors


class Accumulator(nn.Module):
    def __init__(self):
        super().__init__()
        self.recurrent = nn.GRU(1, 32)
        self.readout = nn.Linear(32, 1)

    def __call__(self, values, hidden=None):
        states = self.recurrent(values, hidden)
        return self.readout(states)[..., 0], states[..., -1, :]


class LinearAccumulator(nn.Module):
    """Learn the coefficients of h_next = w_h*h + w_x*x.

    The linear recurrence is an explicit architectural prior. The two weights
    are randomly initialized and learned from the same prefix-sum examples.
    """

    def __init__(self):
        super().__init__()
        self.cell = nn.Linear(2, 1, bias=False)

    def __call__(self, values, hidden=None):
        if hidden is None:
            hidden = mx.zeros((*values.shape[:-2], 1), dtype=values.dtype)
        outputs = []
        for step in range(values.shape[-2]):
            hidden = self.cell(mx.concatenate([hidden, values[..., step, :]], axis=-1))
            outputs.append(hidden[..., 0])
        return mx.stack(outputs, axis=-1), hidden


def predict(model, values, chunk_size=None):
    values = np.asarray(values, dtype=np.float32)
    if values.ndim != 2 or not values.shape[1] or not np.all(np.isfinite(values)):
        raise ValueError('Require a finite [batch, nonempty sequence] array')
    chunk_size = values.shape[1] if chunk_size is None else chunk_size
    if chunk_size < 1:
        raise ValueError('chunk_size must be positive')
    hidden, predictions = None, []
    for start in range(0, values.shape[1], chunk_size):
        output, hidden = model(mx.array(values[:, start:start + chunk_size, None]), hidden)
        mx.eval(output, hidden)
        predictions.append(np.array(output))
    return np.concatenate(predictions, axis=1)


def train(model, seed, steps):
    rng = np.random.default_rng(seed)
    optimizer = optim.Adam(learning_rate=0.001)

    def loss_fn(model, x, targets):
        predicted, _ = model(x)
        return mx.mean((predicted - targets) ** 2)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    start = time.perf_counter()
    for step in range(steps):
        length = [4, 8, 16][step % 3]
        x = rng.uniform(-0.05, 0.05, (64, length, 1)).astype(np.float32)
        target = np.cumsum(x[..., 0], axis=1)
        loss, grads = loss_and_grad(model, mx.array(x), mx.array(target))
        optimizer.update(model, grads)
        mx.eval(model.parameters(), optimizer.state, loss)
        if step % 500 == 0 or step == steps - 1:
            print(f'Accumulator step {step}: loss {loss.item():.8f}', flush=True)
    return time.perf_counter() - start


def evaluate(model, seed):
    rng = np.random.default_rng(seed + 10000)
    results = []
    for length in [4, 8, 16, 32, 64, 128, 256]:
        for distribution in ['iid', 'positive', 'alternating', 'cancellation']:
            if distribution == 'iid':
                values = rng.uniform(-0.05, 0.05, (128, length))
            elif distribution == 'positive':
                values = rng.uniform(0, 0.05, (128, length))
            elif distribution == 'alternating':
                values = np.broadcast_to(np.where(np.arange(length) % 2, -0.05, 0.05), (128, length)).copy()
            else:
                values = np.broadcast_to(np.where(np.arange(length) < length // 2, 0.05, -0.05), (128, length)).copy()
            values = values.astype(np.float32)
            expected = np.cumsum(values.astype(np.float64), axis=1)
            actual = predict(model, values, chunk_size=17)
            in_range = np.abs(expected) <= 0.8  # Maximum possible training sum.
            results.append({
                'length': length, 'distribution': distribution,
                'all_prefixes': errors(expected, actual),
                'final_sum': errors(expected[:, -1], actual[:, -1]),
                'prefixes_inside_possible_training_sum_range': errors(expected[in_range], actual[in_range]) if np.any(in_range) else None,
                'fraction_of_prefixes_outside_possible_training_sum_range': float(np.mean(~in_range)),
                'zero_predictor_rmse': float(np.sqrt(np.mean(expected ** 2))),
            })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=3000)
    parser.add_argument('--architecture', choices=['gru', 'linear'], default='gru')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--load', action='store_true')
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    if args.output is None:
        folder = 'recurrent' if args.architecture == 'gru' else 'recurrent-linear'
        args.output = Path(__file__).parent / 'artifacts' / folder
    args.output.mkdir(parents=True, exist_ok=True)
    mx.random.seed(args.seed)
    model_type = Accumulator if args.architecture == 'gru' else LinearAccumulator
    model = model_type()
    rng = np.random.default_rng(args.seed + 20000)
    probe = rng.uniform(-0.05, 0.05, (32, 16)).astype(np.float32)
    initial = errors(np.cumsum(probe, axis=1), predict(model, probe))
    checkpoint = args.output / 'accumulator.safetensors'
    if args.load:
        model.load_weights(str(checkpoint))
        seconds = None
    else:
        seconds = train(model, args.seed, args.steps)
        model.save_weights(str(checkpoint))
    restored = model_type()
    restored.load_weights(str(checkpoint))
    before, after = predict(model, probe), predict(restored, probe)
    reload_error = float(np.max(np.abs(before - after)))
    long_probe = rng.uniform(-0.05, 0.05, (8, 256)).astype(np.float32)
    full = predict(restored, long_probe)
    streamed = predict(restored, long_probe, chunk_size=17)
    streaming_difference = float(np.max(np.abs(full - streamed)))
    cases = evaluate(restored, args.seed)
    trained_length_iid = [c for c in cases if c['length'] <= 16 and c['distribution'] == 'iid']
    gate = all(c['all_prefixes']['rmse'] < 0.01 and c['all_prefixes']['max_absolute_error'] < 0.05 for c in trained_length_iid) and reload_error == 0 and streaming_difference < 1e-5
    report = {
        'experiment': 'learned_recurrent_running_sum', 'environment': environment(),
        'architecture': args.architecture,
        'seed': args.seed, 'steps': None if args.load else args.steps,
        'training_lengths': [4, 8, 16], 'training_input_range': [-0.05, 0.05],
        'training_seconds': seconds, 'parameters': sum(p.size for _, p in tree_flatten(model.parameters())),
        'random_initialization': initial, 'cases': cases,
        'checkpoint_reload_max_error': reload_error, 'full_vs_chunked_max_error': streaming_difference,
        'trained_length_iid_and_streaming_gates_passed': bool(gate),
        'all_longer_iid_lengths_rmse_below_0_01': all(c['all_prefixes']['rmse'] < 0.01 for c in cases if c['distribution'] == 'iid' and c['length'] > 16),
        'learned_linear_weights': np.array(restored.cell.weight).tolist() if args.architecture == 'linear' else None,
        'limits': 'Models learn from prefix-sum labels. The linear variant has an explicit linear-recurrence architectural prior and two learned weights; the GRU is nonlinear and larger, so this is not a matched-capacity comparison. Hidden state is passed explicitly between chunks. Length and input-distribution extrapolation are reported separately and have no success gate. The possible training sum interval is wider than its typical training distribution, so the in-range metric alone does not establish in-distribution performance.',
    }
    suffix = '-reloaded' if args.load else ''
    (args.output / f'recurrent-metrics{suffix}.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ['seed', 'parameters', 'training_seconds', 'trained_length_iid_and_streaming_gates_passed', 'all_longer_iid_lengths_rmse_below_0_01']}, indent=2))
    print(json.dumps([c for c in cases if c['distribution'] == 'iid'], indent=2))
    if not gate:
        raise SystemExit('Trained-length accuracy or state persistence gate failed')


if __name__ == '__main__':
    main()
