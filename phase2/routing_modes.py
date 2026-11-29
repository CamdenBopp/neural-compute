"""Post-hoc hard/soft routing comparison without retraining any checkpoint."""

import argparse
import json

import mlx.core as mx
import numpy as np

from phase2.benchmark import evaluate_graphs, evaluate_numerical, graph_suite, numerical_sets
from phase2.common import digest, finish_run, new_run, timed_inference
from phase2.core import HardRoutedCore, MODELS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-run', required=True, help='Directory of a completed shared-core run')
    args = parser.parse_args()
    from pathlib import Path
    source = Path(args.core_run)
    old = json.loads((source / 'metrics.json').read_text())
    config = {'core_run': str(source.resolve()), 'source_metrics_sha256': digest(source / 'metrics.json'),
              'models': ['soft_moe', 'native_routed', 'parameterized_routed'],
              'selection': 'Post-hoc argmax of the already learned gate; weights do not change',
              'seeds': old['configuration']['seeds']}
    directory, provenance = new_run('routing_modes', config)
    datasets = numerical_sets()
    graphs = graph_suite()
    coordinates = np.random.default_rng(1702).uniform(-1, 1, (512, 2)).astype(np.float32)
    timing_x = mx.array(np.random.default_rng(1703).uniform(-1, 1, (8192, 2)).astype(np.float32))
    timing_op = mx.array(np.tile(np.arange(4, dtype=np.int32), 2048))
    rows = []
    for seed in config['seeds']:
        for name in config['models']:
            model = MODELS[name]()
            checkpoint = source / f'{name}-seed-{seed}.safetensors'
            before = digest(checkpoint)
            model.load_weights(str(checkpoint))
            mx.eval(model.parameters())
            probabilities = np.array(model.routing(mx.arange(4, dtype=mx.int32)))
            modes = {}
            for mode, core in [('soft', model), ('hard', HardRoutedCore(model))]:
                modes[mode] = {'numerical': evaluate_numerical(core, datasets),
                               'expressions': evaluate_graphs(core, graphs, coordinates),
                               'latency_seconds_per_8192_queries': timed_inference(core, timing_x, timing_op)}
            if digest(checkpoint) != before:
                raise RuntimeError('Post-hoc analysis changed its source checkpoint')
            row = {'model': name, 'seed': seed, 'checkpoint_sha256': before,
                   'probabilities': probabilities.tolist(), 'hard_expert_choices': np.argmax(probabilities, axis=-1).tolist(),
                   'modes': modes}
            rows.append(row)
            print(name, seed, 'hard choices', row['hard_expert_choices'], flush=True)
    report = {'configuration': config, 'results': rows,
              'limits': 'Post-hoc inference-policy analysis on existing checkpoints. Hardening a soft MoE can destroy its learned basis mixing; expert identities are not necessarily operation identities. Native candidates are supplied functions, so exact outputs after correct hard routing do not prove arithmetic discovery. Operation codes remain provided.'}
    print(f'Report: {finish_run(directory, provenance, report)}', flush=True)


if __name__ == '__main__':
    main()
