"""Learn a shared next-step policy from valid execution prefixes, then hold out pairs."""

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

from composer import ProgramComposer, infer_programs
from controller import StepController, decode, execute_sequence, load_controller, observe
from experiment import environment
from learn_composer import oracle_program, program_split, task_batch
from precision import StructuredExecutor
from primitives import errors


def train(model, executor, programs, seed, steps):
    rng = np.random.default_rng(seed)
    optimizer = optim.Adam(learning_rate=0.001)

    def loss_fn(model, observations, remaining, labels):
        return nn.losses.cross_entropy(model(observations, remaining), labels, reduction='mean')

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    start = time.perf_counter()
    for step in range(steps):
        demonstrations, lengths, labels, _ = task_batch(rng, programs, 128, [8, 16, 32][step % 3])
        positions = np.floor(rng.random(len(lengths)) * lengths).astype(np.int32)
        current = mx.array(demonstrations[..., 0])
        second, desired = mx.array(demonstrations[..., 1]), mx.array(demonstrations[..., 2])
        # Teacher forcing uses only prefixes of training programs; withheld
        # adjacent pairs never appear in these execution traces.
        for prefix_step in range(2):
            output = executor.step(current, second, mx.array(labels[:, prefix_step])[:, None])
            current = mx.where(mx.array(positions > prefix_step)[:, None], output, current)
        observations, _ = observe(executor, current, second, desired)
        remaining = mx.array((lengths - positions).astype(np.float32))
        next_labels = mx.array(labels[np.arange(len(labels)), positions])
        loss, grads = loss_and_grad(model, observations, remaining, next_labels)
        optimizer.update(model, grads)
        mx.eval(model.parameters(), optimizer.state, loss)
        if step % 1000 == 0 or step == steps - 1:
            print(f'Step controller {step}: loss {loss.item():.6f}', flush=True)
    return time.perf_counter() - start


def evaluate(model, executor, composer, training, testing, seed, beam_width):
    # Held-out tasks use the same generator/order as the paired latent benchmark.
    groups = [('seen_sequences', training, np.random.default_rng(seed + 20000)),
              ('held_out_sequences', testing, np.random.default_rng(seed + 10000))]
    cases = []
    for split, programs, rng in groups:
        for sequence in programs:
            for replicate in range(8):
                support_x = rng.uniform(-1, 1, (16, 2)).astype(np.float32)
                support = np.column_stack([support_x, oracle_program(sequence, support_x)])
                query = rng.uniform(-1, 1, (512, 2)).astype(np.float32)
                greedy = decode(model, executor, support, len(sequence), 1)
                beam = decode(model, executor, support, len(sequence), beam_width)
                feed_forward = infer_programs(composer, support[None, ...], np.array([len(sequence)]))[0]
                expected = oracle_program(sequence, query)
                methods = {'greedy': greedy['top_policy_program'], 'policy_beam': beam['top_policy_program'],
                           'verified_beam': beam['verified_beam_program'], 'feed_forward': feed_forward,
                           'explicit_correct_sequence': sequence}
                cases.append({'split': split, 'sequence': list(sequence), 'replicate': replicate,
                              'programs': {k: list(v) for k, v in methods.items()},
                              'exact_tokens': {k: v == sequence for k, v in methods.items()},
                              'query_errors': {k: errors(expected, execute_sequence(executor, v, query)) for k, v in methods.items()},
                              'correct_sequence_in_final_beam': sequence in beam['final_beam'],
                              'expanded_candidate_edges': beam['expanded_candidate_edges'],
                              'verified_support_rmse': beam['verified_support_rmse']})
    # Longer tasks are new lengths as well as new operation combinations.
    rng = np.random.default_rng(seed + 30000)
    for length in [4, 8]:
        for replicate in range(24):
            sequence = tuple(int(t) for t in rng.integers(0, 3, length))
            support_x = rng.uniform(-1, 1, (16, 2)).astype(np.float32)
            support = np.column_stack([support_x, oracle_program(sequence, support_x)])
            query = rng.uniform(-1, 1, (512, 2)).astype(np.float32)
            greedy = decode(model, executor, support, length, 1)
            beam = decode(model, executor, support, length, beam_width)
            methods = {'greedy': greedy['top_policy_program'], 'policy_beam': beam['top_policy_program'],
                       'verified_beam': beam['verified_beam_program'], 'explicit_correct_sequence': sequence}
            expected = oracle_program(sequence, query)
            cases.append({'split': f'unseen_length_{length}', 'sequence': list(sequence), 'replicate': replicate,
                          'programs': {k: list(v) for k, v in methods.items()},
                          'exact_tokens': {k: v == sequence for k, v in methods.items()},
                          'query_errors': {k: errors(expected, execute_sequence(executor, v, query)) for k, v in methods.items()},
                          'correct_sequence_in_final_beam': sequence in beam['final_beam'],
                          'expanded_candidate_edges': beam['expanded_candidate_edges'],
                          'verified_support_rmse': beam['verified_support_rmse']})
    summary = {}
    for split in sorted({c['split'] for c in cases}):
        group = [c for c in cases if c['split'] == split]
        methods = list(group[0]['programs'])
        summary[split] = {'tasks': len(group),
                          'exact_sequence_accuracy': {method: float(np.mean([c['exact_tokens'][method] for c in group])) for method in methods},
                          'mean_query_rmse': {method: float(np.mean([c['query_errors'][method]['rmse'] for c in group])) for method in methods},
                          'fraction_query_rmse_below_0_01': {method: float(np.mean([c['query_errors'][method]['rmse'] < 0.01 for c in group])) for method in methods},
                          'correct_sequence_in_beam_fraction': float(np.mean([c['correct_sequence_in_final_beam'] for c in group])),
                          'mean_expanded_candidate_edges': float(np.mean([c['expanded_candidate_edges'] for c in group]))}
    return cases, summary


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=6000)
    parser.add_argument('--beam-width', type=int, default=2)
    parser.add_argument('--profile', type=Path, default=root / 'artifacts/precision')
    parser.add_argument('--composer', type=Path, default=root / 'artifacts/composer/composer.safetensors')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/controller')
    parser.add_argument('--no-residual-features', action='store_true')
    parser.add_argument('--load', action='store_true')
    args = parser.parse_args()
    if args.steps < 1 or not 1 <= args.beam_width <= 8:
        parser.error('Require positive steps and beam width in [1,8]')
    args.output.mkdir(parents=True, exist_ok=True)
    config = {'version': 1, 'residual_features': not args.no_residual_features}
    mx.random.seed(args.seed)
    executor = StructuredExecutor(args.profile)
    composer = ProgramComposer()
    composer.load_weights(str(args.composer))
    training, testing = program_split()
    if args.load:
        if json.loads((args.output / 'controller.json').read_text()) != config:
            raise ValueError('Controller configuration differs from requested feature setting')
        model = load_controller(args.output)
        seconds = None
    else:
        model = StepController(residual_features=config['residual_features'])
        seconds = train(model, executor, training, args.seed, args.steps)
        model.save_weights(str(args.output / 'controller.safetensors'))
        (args.output / 'controller.json').write_text(json.dumps(config, indent=2) + '\n')
    cases, summary = evaluate(model, executor, composer, training, testing, args.seed, args.beam_width)
    restored = load_controller(args.output)
    probe = np.random.default_rng(12345).uniform(-1, 1, (16, 2)).astype(np.float32)
    support = np.column_stack([probe, oracle_program((0, 2), probe)])
    if decode(model, executor, support, 2, args.beam_width) != decode(restored, executor, support, 2, args.beam_width):
        raise RuntimeError('Controller reload changed decoding')
    report = {
        'experiment': 'state_conditioned_next_operation_controller', 'environment': environment(),
        'seed': args.seed, 'steps': None if args.load else args.steps, 'training_seconds': seconds,
        'configuration': config, 'beam_width': args.beam_width,
        'parameters': sum(p.size for _, p in tree_flatten(model.parameters())),
        'training_sequences': [list(s) for s in training], 'held_out_sequences': [list(s) for s in testing],
        'training_supervision': 'Next-operation labels at sampled teacher-forced prefixes of the 21 permitted training programs',
        'profile_sha256': hashlib.sha256((args.profile / 'profile.json').read_bytes()).hexdigest(),
        'operator_weights_sha256': {name: hashlib.sha256((args.profile / f'{name}.safetensors').read_bytes()).hexdigest() for name in ['compute', 'multiply', 'decay']},
        'summary': summary, 'cases': cases, 'checkpoint_decoding_equal': True,
        'limits': 'Controller observes intermediate numerical state, desired outputs and frozen neural candidate projections. Residual/squared-residual features are an explicit prior. Caller supplies chain length/grammar. Greedy decoding is learned sequential selection; beam decoding uses conventional pruning, and verified beam adds support-residual selection. No withheld adjacent pair is in training traces. This is not arbitrary graph discovery; longer lengths are separate extrapolation tests.',
    }
    suffix = '-reloaded' if args.load else ''
    (args.output / f'controller-metrics{suffix}.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
