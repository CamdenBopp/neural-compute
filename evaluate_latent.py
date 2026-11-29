"""Compare task-time latent fitting, random candidates and exhaustive search."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np

from composer import ProgramComposer, execute_candidates, infer_programs, search_program
from experiment import environment
from latent_program import fit_programs
from learn_composer import oracle_program, program_split
from primitives import errors
from routing import Executor


def primitive_hashes(directory):
    return {name: hashlib.sha256((directory / f'{name}.safetensors').read_bytes()).hexdigest() for name in ['compute', 'multiply', 'decay']}


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=400)
    parser.add_argument('--restarts', type=int, default=8)
    parser.add_argument('--primitives', type=Path, default=root / 'artifacts')
    parser.add_argument('--profile', choices=['mlp', 'structured'], default='mlp')
    parser.add_argument('--composer', type=Path, default=root / 'artifacts/composer/composer.safetensors')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/latent')
    args = parser.parse_args()
    if args.steps < 1 or args.restarts < 1:
        parser.error('--steps and --restarts must be positive')
    args.output.mkdir(parents=True, exist_ok=True)
    if args.profile == 'structured':
        from precision import StructuredExecutor
        executor = StructuredExecutor(args.primitives)
    else:
        executor = Executor(args.primitives)
    composer = ProgramComposer()
    composer.load_weights(str(args.composer))
    hashes = primitive_hashes(args.primitives)
    _, testing = program_split()
    rng = np.random.default_rng(args.seed + 10000)
    tasks = []
    for sequence in testing:
        for replicate in range(8):
            coordinates = rng.uniform(-1, 1, (16, 2)).astype(np.float32)
            support = np.column_stack([coordinates, oracle_program(sequence, coordinates)])
            query = rng.uniform(-1, 1, (512, 2)).astype(np.float32)
            tasks.append({'sequence': sequence, 'replicate': replicate, 'support': support, 'query': query})
    start = time.perf_counter()
    cases = []
    for length in [2, 3]:
        group = [t for t in tasks if len(t['sequence']) == length]
        for offset in range(0, len(group), 8):
            batch = group[offset:offset + 8]
            fitted = fit_programs(executor, np.array([t['support'] for t in batch]), length,
                                  seed=args.seed + offset + length * 100, steps=args.steps, restarts=args.restarts)
            neural_programs = infer_programs(composer, np.array([t['support'] for t in batch]), np.full(len(batch), length, dtype=int))
            for i, task in enumerate(batch):
                selected = fitted['programs'][i]
                random_control = fitted['random_control_programs'][i]
                searched, search_error = search_program(executor, task['support'], length)
                expected = oracle_program(task['sequence'], task['query'])
                inferred, random, exhaustive, explicit, neural = execute_candidates(executor, [selected, random_control, searched, task['sequence'], neural_programs[i]], task['query'])
                cases.append({
                    'sequence': list(task['sequence']), 'replicate': task['replicate'],
                    'latent_sequence': list(selected), 'random_sequence': list(random_control), 'searched_sequence': list(searched),
                    'latent_exact_tokens': selected == task['sequence'],
                    'neural_exact_tokens': neural_programs[i] == task['sequence'],
                    'neural_sequence': list(neural_programs[i]), 'neural': errors(expected, neural),
                    'random_exact_tokens': random_control == task['sequence'],
                    'search_exact_tokens': searched == task['sequence'],
                    'latent': errors(expected, inferred), 'random_candidates': errors(expected, random),
                    'exhaustive_search': errors(expected, exhaustive), 'explicit_correct_sequence': errors(expected, explicit),
                    'latent_support_rmse': fitted['support_rmse'][i],
                    'random_support_rmse': fitted['random_control_support_rmse'][i],
                    'search_support_rmse': search_error,
                })
            print(f'Length {length}: fitted {min(offset + 8, len(group))}/{len(group)} tasks', flush=True)
    if hashes != primitive_hashes(args.primitives):
        raise RuntimeError('Latent fitting modified frozen primitive files')
    summary = {
        'tasks': len(cases), 'exact_sequence_accuracy': {method: float(np.mean([c[f'{method}_exact_tokens'] for c in cases])) for method in ['neural', 'latent', 'random', 'search']},
        'mean_query_rmse': {method: float(np.mean([c[method]['rmse'] for c in cases])) for method in ['neural', 'latent', 'random_candidates', 'exhaustive_search', 'explicit_correct_sequence']},
        'fraction_query_rmse_below_0_01': {method: float(np.mean([c[method]['rmse'] < 0.01 for c in cases])) for method in ['neural', 'latent', 'random_candidates', 'exhaustive_search', 'explicit_correct_sequence']},
    }
    report = {
        'experiment': 'task_time_latent_program_fitting', 'environment': environment(),
        'seed': args.seed, 'optimizer_steps_per_task': args.steps, 'parallel_restarts': args.restarts,
        'execution_profile': args.profile,
        'latent_parameters_per_restart': '3 * supplied chain length', 'seconds': time.perf_counter() - start,
        'primitive_sha256': hashes, 'summary': summary, 'cases': cases,
        'composer_sha256': hashlib.sha256(args.composer.read_bytes()).hexdigest(),
        'limits': 'Task-time gradient optimization fits soft operation gates to numerical support examples; frozen expert weights are never optimized. Final programs are discretized and selected by hard-program support residual, then tested on independent queries. Caller supplies chain length and grammar. This is per-task adaptation with multiple restarts, not feed-forward compositional generalization. Random control selects the best initial hard candidate with the same number of starts; enumeration searches the complete bounded space.',
    }
    (args.output / 'latent-metrics.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
