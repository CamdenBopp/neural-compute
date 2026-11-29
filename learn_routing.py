"""Train a demonstration-based primitive selector; measure untrained graphs."""

import argparse
import hashlib
import itertools
import json
import time
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from mlx.utils import tree_flatten

from experiment import environment
from primitives import errors, write_audio, write_image
from routing import Executor, Selector, select


# Only these oracle functions generate training labels and evaluation references.
# The deployable executor is in routing.py and contains no analytic sine/exp.
def oracle(operation, a, b):
    if operation == 0:
        return np.sin(np.pi * a)
    if operation == 1:
        return a * b
    if operation == 2:
        return np.exp(-3 * (a + 1))
    raise ValueError(operation)


def examples(rng, count, support, include_reject=False):
    labels = rng.integers(0, 3, count)
    inputs = rng.uniform(-1, 1, (count, support, 2))
    a, b = inputs[..., 0], inputs[..., 1]
    targets = np.stack([oracle(i, a, b) for i in range(3)], axis=-1)
    outputs = np.take_along_axis(targets, np.broadcast_to(labels[:, None, None], (count, support, 1)), axis=-1)[..., 0]
    if include_reject:
        corrupted = rng.random(count) < 0.25
        # Preserve output marginals exactly; destroy input/output correspondence.
        shifts = rng.integers(1, support, count)
        indices = (np.arange(support)[None, :] + shifts[:, None]) % support
        mismatched = np.take_along_axis(outputs, indices, axis=1)
        outputs = np.where(corrupted[:, None], mismatched, outputs)
        labels[corrupted] = 3
    return np.concatenate([inputs, outputs[..., None]], axis=-1).astype(np.float32), labels.astype(np.int32)


def train_selector(selector, seed, steps):
    rng = np.random.default_rng(seed)
    optimizer = optim.Adam(learning_rate=0.001)

    def loss_fn(model, demonstrations, labels):
        return nn.losses.cross_entropy(model(demonstrations), labels, reduction='mean')

    loss_and_grad = nn.value_and_grad(selector, loss_fn)
    start = time.perf_counter()
    for step in range(steps):
        # Vary support size; all training tasks contain a single primitive only.
        demonstrations, labels = examples(rng, 128, [4, 8, 16][step % 3], include_reject=True)
        loss, grads = loss_and_grad(selector, mx.array(demonstrations), mx.array(labels))
        optimizer.update(selector, grads)
        mx.eval(selector.parameters(), optimizer.state, loss)
        if step % 500 == 0 or step == steps - 1:
            print(f'Selector step {step:4d}: loss {loss.item():.6f}', flush=True)
    return time.perf_counter() - start


def classification_report(selector, rng, count=3000, support=8):
    demonstrations, labels = examples(rng, count, support, include_reject=True)
    predicted, probabilities = select(selector, demonstrations)
    shuffled, _ = select(selector, demonstrations[:, ::-1])
    confusion = np.zeros((4, 4), dtype=int)
    np.add.at(confusion, (labels, predicted), 1)
    return {
        'support_examples': support, 'tasks': count,
        'accuracy': float(np.mean(predicted == labels)),
        'supported_accuracy': float(np.mean(predicted[labels != 3] == labels[labels != 3])),
        'corrupted_pair_rejection_rate': float(np.mean(predicted[labels == 3] == 3)),
        'confusion_matrix': confusion.tolist(),
        'demonstration_permutation_agreement': float(np.mean(predicted == shuffled)),
        'mean_confidence': float(np.mean(np.max(probabilities, axis=-1))),
    }


def oracle_graph(graph, coordinates, mapping):
    registers = [coordinates[..., 0], coordinates[..., 1]]
    for operation, left, right in graph:
        registers.append(oracle(int(mapping[operation]), registers[left], registers[right]))
    return registers[-1]


def graph_suite(rng, bank_mapping):
    inverse = {int(op): slot for slot, op in enumerate(bank_mapping)}
    graphs = []
    # Exhaust all operation chains through length three: 3 + 9 + 27 = 39.
    for depth in [1, 2, 3]:
        for operations in itertools.product(range(3), repeat=depth):
            graph = [(inverse[op], 0 if i == 0 else i + 1, 1) for i, op in enumerate(operations)]
            graphs.append({'family': f'exhaustive_chain_{depth}', 'graph': graph})
    # Longer chains stress accumulated approximation error. Never train on them.
    for depth in [4, 8]:
        for _ in range(24):
            graph = [(inverse[int(rng.integers(3))], 0 if i == 0 else i + 1, 1) for i in range(depth)]
            graphs.append({'family': f'random_chain_{depth}', 'graph': graph})
    # Branches can read both previous outputs rather than just an accumulator.
    for _ in range(24):
        graph = []
        for i in range(6):
            left, right = (0, 1) if i == 0 else (i + 1, int(rng.integers(i + 2)))
            graph.append((inverse[int(rng.integers(3))], left, right))
        graphs.append({'family': 'branching_6', 'graph': graph})
    return graphs


def summarize_cases(cases):
    families = {}
    for family in sorted(set(case['family'] for case in cases)):
        group = [case for case in cases if case['family'] == family]
        families[family] = {
            'graphs': len(group),
            'mean_rmse': float(np.mean([c['learned_routing']['rmse'] for c in group])),
            'worst_rmse': max(c['learned_routing']['rmse'] for c in group),
            'worst_absolute_error': max(c['learned_routing']['max_absolute_error'] for c in group),
            'untrained_selector_mean_rmse': float(np.mean([c['untrained_routing']['rmse'] for c in group])),
            'wrong_mapping_mean_rmse': float(np.mean([c['wrong_mapping']['rmse'] for c in group])),
            'routing_vs_explicit_max_difference': max(c['routing_vs_explicit_max_difference'] for c in group),
            'graphs_meeting_numerical_target': sum(c['learned_routing']['rmse'] < 0.01 and c['learned_routing']['max_absolute_error'] < 0.05 for c in group),
        }
    return families


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=5000)
    parser.add_argument('--primitives', type=Path, default=Path(__file__).parent / 'artifacts')
    parser.add_argument('--output', type=Path, default=Path(__file__).parent / 'artifacts' / 'routing')
    parser.add_argument('--load', action='store_true')
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    for name in ['compute', 'multiply', 'decay']:
        if not (args.primitives / f'{name}.safetensors').is_file():
            parser.error(f'Missing {name} weights; run experiment.py and composition.py first')
    args.output.mkdir(parents=True, exist_ok=True)
    mx.random.seed(args.seed)
    selector = Selector()
    rng = np.random.default_rng(args.seed + 10000)  # Independent of training RNG.
    initial = classification_report(selector, np.random.default_rng(args.seed + 20000))
    untrained = Selector()
    untrained.update(selector.parameters())
    if args.load:
        selector.load_weights(str(args.output / 'selector.safetensors'))
        mx.eval(selector.parameters())
        seconds = None
    else:
        seconds = train_selector(selector, args.seed, args.steps)
        selector.save_weights(str(args.output / 'selector.safetensors'))
    before_reload = np.array(selector(mx.array(examples(np.random.default_rng(1234), 32, 8)[0])))
    restored = Selector()
    restored.load_weights(str(args.output / 'selector.safetensors'))
    after_reload = np.array(restored(mx.array(examples(np.random.default_rng(1234), 32, 8)[0])))
    reload_error = float(np.max(np.abs(before_reload - after_reload)))
    selector = restored
    classification = [classification_report(selector, rng, support=support) for support in [4, 8, 16, 32]]
    # Withhold the names and randomly permute the demonstration-bank ordering.
    mapping = rng.permutation(3)
    bank = []
    for operation in mapping:
        inputs = rng.uniform(-1, 1, (8, 2))
        bank.append(np.column_stack([inputs, oracle(int(operation), inputs[:, 0], inputs[:, 1])]))
    bank = np.array(bank, dtype=np.float32)
    choices, confidence = select(selector, bank)
    # Force the untrained numerical baseline to choose among the three experts;
    # otherwise an untrained reject choice would not be an executable baseline.
    untrained_logits = np.array(untrained(mx.array(bank)))
    untrained_choices = np.argmax(untrained_logits[:, :3], axis=-1)
    executor = Executor(args.primitives)
    coordinates = rng.uniform(-1, 1, (2048, 2)).astype(np.float32)
    cases = []
    for item in graph_suite(rng, mapping):
        graph = item['graph']
        expected = oracle_graph(graph, coordinates, mapping)
        learned = executor.run(graph, coordinates, choices)
        explicit = executor.run(graph, coordinates, mapping)
        untrained_result = executor.run(graph, coordinates, untrained_choices)
        wrong = executor.run(graph, coordinates, (mapping + 1) % 3)
        cases.append({
            **item, 'learned_routing': errors(expected, learned),
            'explicit_routing': errors(expected, explicit),
            'untrained_routing': errors(expected, untrained_result),
            'wrong_mapping': errors(expected, wrong),
            'routing_vs_explicit_max_difference': float(np.max(np.abs(learned - explicit))),
        })
    # Different renderers consume the same graph, selector and expert weights.
    inverse = {int(op): slot for slot, op in enumerate(mapping)}
    fade_graph = [(inverse[0], 0, 1), (inverse[2], 1, 0), (inverse[1], 2, 3)]
    sample_rate = 44100
    t = np.arange(2 * sample_rate) / sample_rate
    phase = (440 * t + 0.5) % 1 - 0.5
    audio_coords = np.stack([2 * phase, 2 * (5 * t / 2) / 6 - 1], axis=-1).astype(np.float32)
    audio = executor.run(fade_graph, audio_coords, choices)
    write_audio(args.output / 'selected-fading-tone.wav', audio)
    axis = np.linspace(0, 8, 512)
    xx, yy = np.meshgrid(axis, axis)
    phase = (xx + yy + 0.5) % 1 - 0.5
    image_coords = np.stack([2 * phase, 2 * (5 * yy / 8) / 6 - 1], axis=-1).astype(np.float32)
    pixels = executor.run(fade_graph, image_coords, choices)
    write_image(args.output / 'selected-fading-pattern.png', pixels)
    media = {
        'audio': errors(np.sin(2 * np.pi * 440 * t) * np.exp(-5 * t / 2), audio),
        'image': errors(np.sin(2 * np.pi * (xx + yy)) * np.exp(-5 * yy / 8), pixels),
    }
    families = summarize_cases(cases)
    # Separate routing success from numerical error accumulation at greater depth.
    routing_passed = all(c['supported_accuracy'] >= 0.99 and c['corrupted_pair_rejection_rate'] >= 0.95 and c['demonstration_permutation_agreement'] == 1 for c in classification if c['support_examples'] >= 8) and np.array_equal(choices, mapping) and reload_error == 0 and all(c['routing_vs_explicit_max_difference'] == 0 for c in cases)
    numerical_passed = all(m['rmse'] < 0.01 and m['max_absolute_error'] < 0.05 for m in media.values())
    report = {
        'experiment': 'demonstration_conditioned_routing_with_rejection', 'environment': environment(),
        'seed': args.seed, 'training_steps': None if args.load else args.steps,
        'training_seconds': seconds, 'parameters': sum(p.size for _, p in tree_flatten(selector.parameters())),
        'training_composite_examples': 0, 'training_support_sizes': [4, 8, 16],
        'random_initialization': initial, 'classification': classification,
        'checkpoint_reload_max_error': reload_error,
        'bank_oracle_mapping': mapping.tolist(), 'bank_learned_mapping': choices.tolist(),
        'bank_confidence': confidence.tolist(),
        'primitive_sha256': {name: hashlib.sha256((args.primitives / f'{name}.safetensors').read_bytes()).hexdigest() for name in ['compute', 'multiply', 'decay']},
        'families': families, 'cases': cases, 'media': media,
        'graph_numerical_target': {'rmse_below': 0.01, 'max_absolute_error_below': 0.05, 'is_exit_gate': False},
        'all_graphs_meet_numerical_target': all(f['graphs_meeting_numerical_target'] == f['graphs'] for f in families.values()),
        'routing_passed': bool(routing_passed), 'media_accuracy_passed': bool(numerical_passed),
        'passed': bool(routing_passed and numerical_passed),
        'limits': 'Closed set of three known operations plus rejection trained on shuffled input/output pairs. Rejection is not a guarantee for arbitrary unknown functions. Selector sees numerical demonstrations, not names or operation IDs. Caller supplies graph topology and coordinates. Domains are normalized and intermediate predictions clipped. Deep graphs measure accumulating approximation error and have no numerical pass gate. No graph discovery, new primitive invention, learned language, or exact arithmetic.',
    }
    suffix = '-reloaded' if args.load else ''
    (args.output / f'routing-metrics{suffix}.json').write_text(json.dumps(report, indent=2) + '\n')
    (args.output / 'demonstrations.json').write_text(json.dumps({'triples': bank.tolist(), 'graph': fade_graph}, indent=2) + '\n')
    short = {key: value for key, value in report.items() if key not in ['cases', 'bank_confidence']}
    print(json.dumps(short, indent=2))
    if not report['passed']:
        raise SystemExit('Routing or media accuracy gate failed; inspect routing-metrics.json')


if __name__ == '__main__':
    main()
