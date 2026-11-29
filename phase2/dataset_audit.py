"""Replay numeric RNG streams and verify exact coordinate separation."""

import argparse
import ast
import json
import tarfile
from pathlib import Path

import numpy as np

from phase2.benchmark import numerical_sets
from phase2.common import ROOT, digest, finish_run, new_run
from phase2.core_experiment import batch


def function_ast(source, name):
    tree = ast.parse(source)
    node = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name)
    return ast.dump(node, include_attributes=False)


def verify_generator_source(run):
    with tarfile.open(run / 'source.tar.gz') as archive:
        old = archive.extractfile('phase2/core_experiment.py').read().decode()
    current = (ROOT / 'phase2/core_experiment.py').read_text()
    if function_ast(old, 'batch') != function_ast(current, 'batch'):
        raise RuntimeError('Current batch generator differs from archived run')


def coordinate_keys(coordinates):
    return np.ascontiguousarray(coordinates, dtype=np.float32).view(np.uint64).ravel()


def replay(seed, steps, count, operations, test_keys):
    rng = np.random.default_rng(seed)
    overlaps = 0
    for _ in range(steps):
        coordinates, _, _ = batch(rng, count, operations)
        keys = coordinate_keys(np.array(coordinates))
        positions = np.searchsorted(test_keys, keys)
        valid = positions < len(test_keys)
        overlaps += int(np.sum(test_keys[positions[valid]] == keys[valid]))
    return {'generated_coordinates': steps * count * len(operations), 'exact_evaluation_coordinate_overlaps': overlaps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-run', type=Path, required=True)
    parser.add_argument('--transfer-run', type=Path, required=True)
    args = parser.parse_args()
    for run in [args.core_run, args.transfer_run]:
        verify_generator_source(run)
    core = json.loads((args.core_run / 'metrics.json').read_text())['configuration']
    transfer = json.loads((args.transfer_run / 'metrics.json').read_text())['configuration']
    config = {'core_metrics_sha256': digest(args.core_run / 'metrics.json'),
              'transfer_metrics_sha256': digest(args.transfer_run / 'metrics.json'),
              'method': 'Replay the archived-equivalent batch function and compare exact float32 coordinate bit patterns; operation identity is ignored, which is stricter than example identity.'}
    directory, provenance = new_run('dataset_separation', config)
    test_keys = np.unique(np.concatenate([coordinate_keys(values) for values in numerical_sets().values()]))
    rows = []
    for seed in core['seeds']:
        rows.append({'stream': 'core_training', 'seed': seed,
                     **replay(seed, core['steps'], 64, (0, 1, 2, 3), test_keys)})
    for seed in transfer['seeds']:
        for target in transfer['targets']:
            # The two pretraining protocols have the same number of coordinates
            # per step; changing label contents does not change shuffle's draws.
            for protocol, count, operations in [('other_pretraining', 64, tuple(i for i in range(4) if i != target)),
                                                 ('target_only_pretraining', 192, (target,))]:
                rows.append({'stream': protocol, 'seed': seed, 'target': target,
                             **replay(seed + 50000 + target, transfer['pretraining_steps'], count, operations, test_keys)})
            rows.append({'stream': 'target_adaptation', 'seed': seed, 'target': target,
                         **replay(seed + 60000 + target, max(transfer['adaptation_milestones']), 64, (target,), test_keys)})
    clean = all(row['exact_evaluation_coordinate_overlaps'] == 0 for row in rows)
    report = {'configuration': config, 'evaluation_coordinates': len(test_keys), 'streams': rows,
              'exact_numeric_point_separation_passed': clean,
              'limits': 'This verifies exact point disjointness for the replayed numeric streams. It does not imply unseen mathematical semantics, independence between nearby points, or autonomous structural generalization. Expression topologies remain supplied.'}
    print(f'Report: {finish_run(directory, provenance, report)}', flush=True)
    if not clean:
        raise SystemExit('Exact numeric train/evaluation overlap found; results preserved')


if __name__ == '__main__':
    main()
