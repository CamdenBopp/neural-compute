"""Infer a bounded program from numerical examples and evaluate new coordinates."""

import argparse
import json
from pathlib import Path

import numpy as np

from composer import ProgramComposer, execute_candidates, infer_programs, search_program
from latent_program import fit_programs
from routing import Executor, validate_demonstrations


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', type=Path, default=root / 'artifacts/composer/example-task.json')
    parser.add_argument('--method', choices=['neural', 'latent', 'search', 'controller', 'beam'], default='search')
    parser.add_argument('--controller', type=Path, default=root / 'artifacts/controller')
    parser.add_argument('--beam-width', type=int, default=2)
    parser.add_argument('--composer', type=Path, default=root / 'artifacts/composer/composer.safetensors')
    parser.add_argument('--primitives', type=Path, default=root / 'artifacts')
    parser.add_argument('--profile', choices=['mlp', 'structured'], default='mlp')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/inferred-program.json')
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    request = json.loads(args.request.read_text())
    support = validate_demonstrations(np.array(request['triples'])[None, ...])[0]
    length = request['length']
    if args.profile == 'structured':
        from precision import StructuredExecutor
        executor = StructuredExecutor(args.primitives)
    else:
        executor = Executor(args.primitives)
    if args.method == 'search':
        sequence, residual = search_program(executor, support, length)
    elif args.method == 'neural':
        model = ProgramComposer()
        model.load_weights(str(args.composer))
        sequence = infer_programs(model, support[None, ...], np.array([length]))[0]
        predictions = execute_candidates(executor, [sequence], support[:, :2])[0]
        residual = float(np.sqrt(np.mean((predictions - support[:, 2]) ** 2)))
    elif args.method == 'latent':
        fit = fit_programs(executor, support[None, ...], length, seed=args.seed)
        sequence, residual = fit['programs'][0], fit['support_rmse'][0]
    else:
        from controller import decode, load_controller
        if args.profile != 'structured':
            parser.error('The controller was evaluated with --profile structured and a corresponding --primitives directory')
        model = load_controller(args.controller)
        decoded = decode(model, executor, support, length, 1 if args.method == 'controller' else args.beam_width)
        key = 'top_policy_program' if args.method == 'controller' else 'verified_beam_program'
        sequence = decoded[key]
        residual = decoded['top_policy_support_rmse' if args.method == 'controller' else 'verified_support_rmse']
    from controller import execute_sequence
    predictions = execute_sequence(executor, sequence, request['coordinates'])
    result = {'method': args.method, 'operator_profile': args.profile, 'sequence': list(sequence), 'support_rmse': residual,
              'support_fit_passed': residual < 0.03,
              'coordinates': request['coordinates'], 'values': predictions.tolist(),
              'note': 'Known chain length and three-operation grammar. A low support residual is not a guarantee for arbitrary requested functions.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'method': args.method, 'sequence': list(sequence), 'support_rmse': residual, 'support_fit_passed': result['support_fit_passed'], 'output': str(args.output)}, indent=2))
    if not result['support_fit_passed']:
        raise SystemExit('Inferred program does not fit the support examples; candidate output is retained for inspection')


if __name__ == '__main__':
    main()
