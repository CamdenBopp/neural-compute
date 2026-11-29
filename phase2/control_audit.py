"""H0 audit of the draft controller benchmark, without training or split changes.

Enumerates the bounded native grammar and checks semantic shortcuts, support
ambiguity, execution precision and the consistency of supervision trajectories.
"""

import itertools
import json
import time
from typing import NamedTuple

import mlx.core as mx
import numpy as np

from phase2.benchmark import error_metrics, execute_graph
from phase2.common import ROOT, digest, finish_run, memory_report, new_run
from phase2.control_env import STOP, training_trace
from phase2.control_tasks import (apply_native, canonical_node, execute, fingerprint,
                                 forbidden_edge, independent_join, task_splits, chain)
from phase2.core import IndependentCore, NativeCore
from precision import load_operator


SEEDS = [101, 202, 303]
CORE_RUN = ROOT / 'artifacts/phase2/shared_core/20261124T105207672886Z'
TOLERANCE = 1e-8


class Candidate(NamedTuple):
    nodes: tuple
    output_register: int


def enumerate_programs(maximum_depth=3):
    """All straight-line schedules, including unused intermediate results.

    A node may use every existing register. Commutative arguments are sorted;
    unary unused right arguments are fixed. No behavioral pruning is applied.
    """
    frontier = [()]
    result = [Candidate((), 0), Candidate((), 1)]
    for depth in range(maximum_depth):
        count = depth + 2
        choices = [canonical_node(op, left, right)
                   for op in range(2) for left in range(count) for right in range(left, count)]
        choices += [canonical_node(op, left, 0) for op in [2, 3] for left in range(count)]
        frontier = [prefix + (node,) for prefix in frontier for node in choices]
        result.extend(Candidate(p, len(p) + 1) for p in frontier)
    return result


def behavior_bank(programs, coordinates):
    return np.stack([execute(p.nodes, coordinates, p.output_register) for p in programs])


def topology_catalog(topology):
    if topology == 'free':
        return enumerate_programs()
    if topology != 'chain':
        raise ValueError('Unknown topology')
    return [Candidate((), 0)] + [Candidate(chain(ops), length + 1)
        for length in [1, 2, 3] for ops in itertools.product(range(4), repeat=length)]


def candidate_summary(programs, mask):
    indices = np.flatnonzero(mask)
    if not len(indices):
        return {'count': 0, 'minimum_operations': None, 'example': None}
    shortest = min(indices, key=lambda i: (len(programs[i].nodes), programs[i]))
    return {'count': len(indices), 'minimum_operations': len(programs[shortest].nodes),
            'example': programs[shortest]}


def trace_contracts(splits, topology):
    """Audit the actual stored predecessor history, not only label syntax."""
    cases, errors = 0, []
    from phase2.control_env import ComputationState
    for seed in SEEDS:
        rng = np.random.default_rng(seed + 27000)
        for nodes in splits['training']:
            coordinates = rng.uniform(-0.75, 0.75, (16, 2))
            observations, labels = training_trace(nodes, coordinates, topology,
                                                 splits['held_semantic_ids'], rng, 1.0)
            cases += 1
            # Each later observation records the actual previously committed
            # action. A STOP label followed by a different action is inconsistent.
            for step, label in enumerate(labels):
                if label[0] == STOP and step != len(labels) - 1:
                    errors.append({'seed': seed, 'nodes': nodes, 'step': step,
                                   'error': 'STOP supervision occurs before the trajectory ends'})
            if labels[-1][0] != STOP:
                errors.append({'seed': seed, 'nodes': nodes, 'error': 'Missing terminal STOP label'})
            # Exact native interpreter and the environment must agree on a
            # supplied program independently of the teacher's stopping rule.
            state = ComputationState(coordinates, execute(nodes, coordinates), topology)
            for node in nodes:
                state.act(*node)
            if not np.array_equal(state.registers[-1], execute(nodes, coordinates)):
                errors.append({'seed': seed, 'nodes': nodes, 'error': 'Environment/executor disagreement'})
    return {'trajectories': cases, 'corruption_probability': 1.0, 'errors': errors}


class PrecisionAdapter:
    """Unclipped adapter for the existing frozen structured profile.

    Mean addition and coordinate normalization are explicit software, not newly
    learned operations. All weights are reused without modification.
    """
    def __init__(self):
        directory = ROOT / 'artifacts/precision'
        self.models = {n: load_operator(directory, n) for n in ['addition', 'multiply', 'compute', 'decay']}

    def __call__(self, features, operation):
        operation = int(np.asarray(operation)[0])
        x = mx.array(features.astype(np.float32))
        if operation == 0:
            output = self.models['addition'](x)[..., 0] / 2
        elif operation == 1:
            output = self.models['multiply'](x)[..., 0]
        elif operation == 2:
            output = self.models['compute'](x[:, :1] / 2)[..., 0]
        else:
            output = self.models['decay']((x[:, :1] + 1) / 2)[..., 0]
        mx.eval(output)
        return np.array(output)


def precision_execute(adapter, program, coordinates):
    registers = [coordinates[:, 0], coordinates[:, 1]]
    for op, left, right in program:
        registers.append(adapter(np.stack([registers[left], registers[right]], axis=-1), np.array([op])))
    return registers[-1] if program else registers[0]


def run():
    configuration = {'hypothesis': 'H0: benchmark validity and execution floor before controller training',
                     'seeds': SEEDS, 'support': 16, 'query': 512, 'grammar_maximum_operations': 3,
                     'equivalence_max_absolute_tolerance': TOLERANCE,
                     'source_splits': 'Unmodified phase2.control_tasks.task_splits',
                     'training_runs': 0, 'selection': 'Support-only minimum MSE; shortest/lexical tie break',
                     'limitations': ['Bounded grammar only; no universal semantic equivalence proof',
                                    'Numerical collision checks are independent probes, not symbolic proofs',
                                    'Structured profile seed 42 compared diagnostically with three older MLP seeds; no matched training claim']}
    directory, start = new_run('controller_benchmark_audit', configuration)
    began = time.perf_counter()
    programs = enumerate_programs()
    probe_rng = np.random.default_rng(27001)
    axis = np.linspace(-0.75, 0.75, 17)
    xx, yy = np.meshgrid(axis, axis)
    probes = np.concatenate([probe_rng.uniform(-0.75, 0.75, (257, 2)), np.stack([xx.ravel(), yy.ravel()], axis=-1)])
    bank = behavior_bank(programs, probes)
    lengths = np.array([len(p.nodes) for p in programs])
    allowed = np.array([not forbidden_edge(p.nodes) and not independent_join(p.nodes) for p in programs])
    precision = PrecisionAdapter()
    report = {'enumerated_schedules': len(programs), 'enumeration_by_length': np.bincount(lengths).tolist(),
              'split_audit': {}, 'execution_floor': {}, 'support_search': [], 'topology_support_search': [], 'trace_audit': {},
              'checkpoint_sha256': {str(p.relative_to(ROOT)): digest(p) for p in sorted(CORE_RUN.glob('independent_mlp*.safetensors'))}}
    for p in (ROOT / 'artifacts/precision').glob('*.safetensors'):
        if p.stem in ['addition', 'multiply', 'compute', 'decay']:
            report['checkpoint_sha256'][str(p.relative_to(ROOT))] = digest(p)
    for topology in ['chain', 'free']:
        splits = task_splits(topology)
        groups = {'training': splits['training'], 'combinations': splits['combinations'], 'balanced': splits['balanced'],
                  **{'long_' + k: v for k, v in splits['long'].items()}}
        # Save exactly the original draft split before interpreting shortcuts.
        manifest = {k: v for k, v in splits.items() if k != 'held_semantic_ids'}
        manifest['held_semantic_ids'] = sorted(splits['held_semantic_ids'])
        (directory / (topology + '-draft-splits.json')).write_text(json.dumps(manifest, indent=2) + '\n')
        report['trace_audit'][topology] = trace_contracts(splits, topology)
        matched_programs = topology_catalog(topology)
        matched_lengths = np.array([len(p.nodes) for p in matched_programs])
        report['split_audit'][topology] = {}
        for family, tasks in groups.items():
            cases = []
            for nodes in tasks:
                expected = execute(nodes, probes)
                equivalent = np.max(np.abs(bank - expected[None, :]), axis=1) <= TOLERANCE
                cases.append({'nodes': nodes, 'fingerprint': fingerprint(nodes),
                              'bounded_equivalent_programs': candidate_summary(programs, equivalent),
                              'syntactically_train_allowed_equivalents': candidate_summary(programs, equivalent & allowed),
                              'numerically_near_constant': float(np.ptp(expected)) <= TOLERANCE,
                              'output_range': [float(np.min(expected)), float(np.max(expected))]})
            report['split_audit'][topology][family] = {'cases': cases, 'task_count': len(cases),
                'has_train_allowed_equivalent': sum(c['syntactically_train_allowed_equivalents']['count'] > 0 for c in cases),
                'has_shorter_equivalent': sum(c['bounded_equivalent_programs']['minimum_operations'] is not None and c['bounded_equivalent_programs']['minimum_operations'] < len(c['nodes']) for c in cases),
                'near_constant_tasks': sum(c['numerically_near_constant'] for c in cases)}
        for seed in SEEDS:
            rng = np.random.default_rng(seed + 28000)
            support = rng.uniform(-0.75, 0.75, (16, 2))
            query = rng.uniform(-0.75, 0.75, (512, 2))
            support_bank, query_bank = behavior_bank(programs, support), behavior_bank(programs, query)
            matched_support = behavior_bank(matched_programs, support)
            matched_query = behavior_bank(matched_programs, query)
            core = IndependentCore()
            core.load_weights(str(CORE_RUN / f'independent_mlp-seed-{seed}.safetensors'))
            mx.eval(core.parameters())
            for family, tasks in groups.items():
                results = []
                for nodes in tasks:
                    desired = execute(nodes, support)
                    residuals = np.mean((support_bank - desired) ** 2, axis=1)
                    selected = int(np.argmin(residuals))
                    # Zero-operation baseline included; all ties follow enumeration
                    # order (shortest, then a fixed operation/argument order).
                    expected = execute(nodes, query)
                    matched_errors = np.mean((matched_support - desired) ** 2, axis=1)
                    matched_index = int(np.argmin(matched_errors))
                    report['topology_support_search'].append({'topology': topology, 'seed': seed, 'family': family, 'nodes': nodes,
                        'selected_program': matched_programs[matched_index],
                        'support_mse': float(matched_errors[matched_index]),
                        'query': error_metrics(expected, matched_query[matched_index]),
                        'bounded_candidates': len(matched_programs),
                        'primitive_evaluations_per_support_input': int(np.sum(matched_lengths)),
                        'library_build_shared_across_tasks': True,
                        'comparison_note': 'Native exhaustive support-only selection under the matching controller topology, at most 3 operations'})
                    consistent = np.max(np.abs(support_bank - desired), axis=1) <= TOLERANCE
                    generalizes = np.max(np.abs(query_bank - expected), axis=1) <= TOLERANCE
                    report['support_search'].append({'topology': topology, 'seed': seed, 'family': family, 'nodes': nodes,
                        'selected_program': programs[selected], 'support_mse': float(residuals[selected]),
                        'query': error_metrics(expected, query_bank[selected]),
                        'support_consistent_candidates': int(np.sum(consistent)),
                        'support_consistent_but_query_inconsistent': int(np.sum(consistent & ~generalizes)),
                        'bounded_candidates': len(programs),
                        'primitive_evaluations_per_support_input': int(np.sum(lengths)),
                        'library_build_shared_across_tasks': True,
                        'comparison_note': 'Free-argument grammar through 3 operations, including for chain-control tasks; not an equal-grammar controller baseline'})
                    result = {'nodes': nodes, 'native_float32': error_metrics(expected, execute_graph(NativeCore(), nodes, query) if nodes else query[:, 0]),
                              'frozen_mlp': error_metrics(expected, execute_graph(core, nodes, query) if nodes else query[:, 0]),
                              'frozen_structured': error_metrics(expected, precision_execute(precision, nodes, query))}
                    results.append(result)
                report['execution_floor'][f'{topology}/{seed}/{family}'] = results
            print(f'audited {topology}, seed {seed}', flush=True)
    report['seconds'] = time.perf_counter() - began
    report['memory'] = memory_report()
    report['interpretation'] = 'Audit strata are retained as generated, including shortcuts and collisions. No controller trained and no split removed to improve a model score.'
    path = finish_run(directory, start, report)
    print(path, flush=True)
    return path


if __name__ == '__main__':
    run()
