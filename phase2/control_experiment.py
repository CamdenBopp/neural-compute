"""H1 pilot: matched recurrent/state-only policies, with no inference goal oracle.

All trained variants receive identical legal corrupted imitation trajectories.
Evaluation ablations are explicitly distinguished from retrained baselines.
"""

import argparse
import json
import time

import mlx.core as mx
import numpy as np
from mlx.utils import tree_flatten

from phase2.adaptive import AdaptiveController, choose_action
from phase2.benchmark import error_metrics
from phase2.common import ROOT, digest, finish_run, memory_report, new_run
from phase2.control_env import ComputationState, STOP
from phase2.control_tasks import execute, fingerprint, task_splits
from phase2.control_training import train_controller


MODES = ['learned_stop', 'no_revision', 'reset_memory', 'oracle_stop', 'supplied_length']


def rollout(model, coordinates, desired, topology, mode, *, supplied_length=None, budget=24):
    if mode not in MODES:
        raise ValueError('Unknown evaluation mode')
    if mode == 'supplied_length' and supplied_length is None:
        raise ValueError('Supplied-length control requires the reference length')
    state = ComputationState(coordinates, desired, topology, budget)
    hidden, actions = None, []
    first_support_success = None
    external_stop = False
    while state.steps < budget and not state.stopped:
        # Diagnostic only in the learned modes. The branch below is enabled
        # exclusively for the distinctly named oracle-stop ablation.
        if topology == 'free':
            index, support_error = state.best_support_register()
        else:
            index = state.current_index
            support_error = float(np.mean((state.registers[index] - desired) ** 2))
        if support_error < 1e-12 and first_support_success is None:
            first_support_success = state.steps
        if mode == 'oracle_stop' and support_error < 1e-12:
            state.output_index = index
            external_stop = True
            break
        if mode == 'supplied_length' and state.native_operations >= supplied_length:
            state.output_index = state.current_index
            external_stop = True
            break
        action, hidden = choose_action(model, state, hidden,
            allow_undo=mode not in ['no_revision', 'supplied_length'],
            mask_stop=mode in ['oracle_stop', 'supplied_length'],
            reset_memory=mode == 'reset_memory')
        if action is None:
            break
        state.act(*action)
        actions.append(action)
    terminated = state.stopped or external_stop
    output = state.output_index if terminated else None
    return {'nodes': tuple(state.nodes), 'output_register': output, 'actions': actions,
            'learned_stop': state.stopped, 'external_stop': external_stop,
            'budget_exhausted': state.steps >= budget and not terminated,
            'steps': state.steps, 'native_operations': state.native_operations, 'undos': state.undos,
            'first_support_success_step': first_support_success,
            'support_error_at_stop': float(np.mean((state.registers[output] - desired) ** 2)) if output is not None else None}


def evaluate(model, splits, topology, seed, maximum_tasks=0):
    groups = {'iid': splits['training'], 'combinations': splits['combinations'], 'balanced': splits['balanced'],
              **{'long_' + k: v for k, v in splits['long'].items()}}
    cases = []
    for family_index, (family, programs) in enumerate(groups.items()):
        for task_index, nodes in enumerate(programs[:maximum_tasks] if maximum_tasks else programs):
            rng = np.random.default_rng(np.random.SeedSequence([29001, seed, family_index, task_index]))
            support = rng.uniform(-.75, .75, (16, 2))
            query = rng.uniform(-.75, .75, (512, 2))
            desired, expected = execute(nodes, support), execute(nodes, query)
            for mode in MODES:
                began = time.perf_counter()
                result = rollout(model, support, desired, topology, mode,
                                 supplied_length=len(nodes) if mode == 'supplied_length' else None)
                result['inference_seconds'] = time.perf_counter() - began
                output = result['output_register']
                result.update({'family': family, 'target_nodes': nodes, 'mode': mode,
                    'query': error_metrics(expected, execute(result['nodes'], query, output)) if output is not None else None})
                result['query_success'] = output is not None and result['query']['max_absolute_error'] <= 1e-5
                result['false_stop'] = result['learned_stop'] and not result['query_success']
                cases.append(result)
    summary = {}
    for family in groups:
        summary[family] = {}
        for mode in MODES:
            group = [r for r in cases if r['family'] == family and r['mode'] == mode]
            summary[family][mode] = {'tasks': len(group), 'query_successes': sum(r['query_success'] for r in group),
                'false_stops': sum(r['false_stop'] for r in group),
                'budget_exhaustions': sum(r['budget_exhausted'] for r in group),
                'mean_native_operations': float(np.mean([r['native_operations'] for r in group])),
                'mean_undos': float(np.mean([r['undos'] for r in group]))}
    return {'summary': summary, 'cases': cases}


def run(steps=100, seeds=(101,), topologies=('chain', 'free'), maximum_tasks=8):
    configuration = {'hypothesis': 'H1: explicit value store, learned arguments/STOP and recurrence',
        'steps': steps, 'seeds': list(seeds), 'topologies': list(topologies), 'maximum_tasks_per_family': maximum_tasks,
        'models': ['recurrent', 'state_only'], 'model_parameters': 67687, 'training_batch': 16,
        'evaluation_modes': MODES, 'inference_action_budget': 24,
        'query_success_max_absolute_tolerance': 1e-5,
        'label_rule': 'Teacher-forced canonical traces plus legal random corruptions, identical RNG per paired model',
        'scope': 'Pilot or fixed predeclared training budget; no claim of fully tuned negative baseline',
        'limitations': ['Balanced family includes syntactic shortcuts identified by H0; report entire family and keep case-level data',
                       'Chain policy cannot express most balanced graphs; compare against matching-topology oracle',
                       'No range-extrapolation or on-policy retraining in this first pilot',
                       'Evaluation modes are ablations of one trained checkpoint, not independently trained variants',
                       'Semantic-filter data-generation cost included in wall time but primitive counts not instrumented']}
    directory, start = new_run('adaptive_controller', configuration)
    report = {'models': {}, 'memory': None}
    for topology in topologies:
        splits = task_splits(topology)
        for seed in seeds:
            for recurrent in [True, False]:
                name = f'{topology}/seed-{seed}/' + ('recurrent' if recurrent else 'state_only')
                print(name, flush=True)
                fingerprint.cache_clear()
                mx.random.seed(seed)
                model = AdaptiveController(recurrent)
                assert sum(v.size for _, v in tree_flatten(model.parameters())) == 67687
                result = {'training': train_controller(model, splits, topology, seed, steps)}
                result['training']['candidate_value_probes_supplied_to_model'] = 0
                result['training']['external_semantic_filter_cost'] = 'Native fingerprint probes, not model observations; counted in wall time only'
                checkpoint = directory / (name.replace('/', '-') + '.safetensors')
                model.save_weights(str(checkpoint))
                result['checkpoint_sha256'] = digest(checkpoint)
                result['evaluation'] = evaluate(model, splits, topology, seed, maximum_tasks)
                reloaded = AdaptiveController(recurrent)
                reloaded.load_weights(str(checkpoint))
                first = splits['training'][0]
                support = np.random.default_rng(30001).uniform(-.75, .75, (16, 2))
                expected = execute(first, support)
                original = rollout(model, support, expected, topology, 'learned_stop')
                restored = rollout(reloaded, support, expected, topology, 'learned_stop')
                result['reload_actions_identical'] = original == restored
                assert result['reload_actions_identical']
                report['models'][name] = result
                # Intermediate results survive a later model failure.
                (directory / (name.replace('/', '-') + '.json')).write_text(json.dumps(result, indent=2) + '\n')
                if memory_report()['mlx_peak_bytes'] >= 2 * 1024 ** 3:
                    raise RuntimeError('Exceeded declared active MLX allocation target')
    report['memory'] = memory_report()
    path = finish_run(directory, start, report)
    print(path, flush=True)
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--steps', type=int, default=100)
    parser.add_argument('--seeds', type=int, nargs='+', default=[101])
    parser.add_argument('--topologies', nargs='+', choices=['chain', 'free'], default=['chain', 'free'])
    parser.add_argument('--maximum-tasks', type=int, default=8)
    args = parser.parse_args()
    if args.steps < 1 or args.maximum_tasks < 0:
        parser.error('Steps must be positive; maximum-tasks must be nonnegative')
    run(args.steps, tuple(args.seeds), tuple(args.topologies), args.maximum_tasks)
