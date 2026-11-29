"""Read-only reconstruction of H1's recorded primary controller rollouts.

Canonical supervisor disagreement is not proof of an incorrect algorithm.
Held-out targets are used for retrospective audit only, never training.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import numpy as np
from phase2.control_env import ComputationState, STOP, UNDO, teacher_action
from phase2.control_tasks import (execute, forbidden_edge, independent_join,
                                 fingerprint, task_splits)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def structural_exclusions(nodes, held_ids):
    reasons = []
    if len(nodes) > 3:
        reasons.append('more_than_three_computed_registers')
    if forbidden_edge(nodes):
        reasons.append('forbidden_producer_consumer_edge')
    if independent_join(nodes):
        reasons.append('independent_computed_branch_join')
    if fingerprint(tuple(nodes)) in held_ids:
        reasons.append('held_out_semantic_fingerprint')
    return reasons


def replay_case(case, support, query, topology, held_ids):
    target = tuple(tuple(node) for node in case['target_nodes'])
    state = ComputationState(support, execute(target, support), topology, budget=24)
    steps = []
    for action in case['actions']:
        correct = teacher_action(state, target)
        action = tuple(action)
        if action[0] != correct[0]:
            disagreement = 'action_head'
        elif topology == 'free' and action[0] == STOP and action[1] != correct[1]:
            disagreement = 'output_register'
        elif topology == 'free' and action[0] < 4 and state.node_for(*action) != correct:
            disagreement = 'operation_operands'
        else:
            disagreement = None
        steps.append({'step': state.steps, 'action': action, 'canonical_supervisor': correct,
                      'disagreement': disagreement, 'computed_registers': len(state.nodes),
                      'training_state_exclusions': structural_exclusions(state.nodes, held_ids)})
        state.act(*action)
    output = state.output_index if state.stopped else None
    if (tuple(state.nodes) != tuple(tuple(n) for n in case['nodes']) or
        output != case['output_register'] or state.stopped != case['learned_stop'] or
        state.steps != case['steps'] or state.undos != case['undos'] or
        state.native_operations != case['native_operations'] or case['external_stop'] or
        (state.steps >= state.budget and not state.stopped) != case['budget_exhausted']):
        raise ValueError('Recorded actions do not reproduce terminal state')
    error = None
    if output is not None:
        error = float(np.max(np.abs(execute(target, query) - execute(state.nodes, query, output))))
        if case['query'] is None or abs(error - case['query']['max_absolute_error']) > 1e-9:
            raise ValueError('Independent-coordinate replay disagrees with saved query error')
    elif case['query'] is not None:
        raise ValueError('Unterminated rollout unexpectedly has a query result')
    success = error is not None and error <= 1e-5
    if success != case['query_success'] or (state.stopped and not success) != case['false_stop']:
        raise ValueError('Saved success/false-stop disagrees with replay')
    first = next((row for row in steps if row['disagreement']), None)
    return {'query_success': success, 'actions': len(steps), 'first_disagreement': first,
            'steps': steps, 'reproduced_query_max_absolute_error': error,
            'terminal_state_reproduced': True}


def run(source, output):
    source = Path(source)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    config = json.loads((source / 'configuration.json').read_text())
    hashes = config['source_sha256']
    for name in ['phase2/control_env.py', 'phase2/control_tasks.py']:
        if digest(name) != hashes[name]:
            raise ValueError('Historical execution semantics changed: ' + name)
    report = json.loads((source / 'metrics.json').read_text())
    summaries = []
    cases = 0
    total_states = 0
    with (output / 'cases.jsonl').open('x') as stream:
        for model_name, model in report['models'].items():
            topology, seed_text, policy = model_name.split('/')
            seed = int(seed_text.removeprefix('seed-'))
            splits = task_splits(topology)
            groups = {'iid': splits['training'], 'combinations': splits['combinations'],
                      'balanced': splits['balanced'], **{'long_' + k: v for k, v in splits['long'].items()}}
            family_indices = {name: i for i, name in enumerate(groups)}
            indices = Counter()
            counts = defaultdict(Counter)
            for case in model['evaluation']['cases']:
                if case['mode'] != 'learned_stop':
                    continue
                family = case['family']
                index = indices[family]
                indices[family] += 1
                if case['target_nodes'] != [list(n) for n in groups[family][index]]:
                    raise ValueError('Historical task ordering/catalog changed')
                rng = np.random.default_rng(np.random.SeedSequence([29001, seed, family_indices[family], index]))
                support = rng.uniform(-.75, .75, (16, 2))
                query = rng.uniform(-.75, .75, (512, 2))
                result = replay_case(case, support, query, topology, splits['held_semantic_ids'])
                group = counts[family]
                group['tasks'] += 1
                group['query_successes'] += result['query_success']
                group['states'] += result['actions']
                first = result['first_disagreement']
                if first:
                    group['canonical_disagreement_tasks'] += 1
                    group['first_disagreement_' + first['disagreement']] += 1
                    group['first_disagreement_at_start'] += first['step'] == 0
                    group['first_disagreement_outside_training_state_filters'] += bool(first['training_state_exclusions'])
                for state in result['steps']:
                    group['states_outside_training_filters'] += bool(state['training_state_exclusions'])
                    group['canonical_action_disagreements'] += state['disagreement'] == 'action_head'
                    group['canonical_operand_disagreements'] += state['disagreement'] in ['operation_operands', 'output_register']
                    for reason in state['training_state_exclusions']:
                        group['state_exclusion_' + reason] += 1
                stream.write(json.dumps({'model': model_name, 'family': family, 'task_index': index,
                                         'target_nodes': case['target_nodes'], **result}) + '\n')
                cases += 1
                total_states += result['actions']
            summaries.append({'model': model_name, 'topology': topology, 'policy': policy,
                              'seed': seed, 'families': {name: dict(c) for name, c in counts.items()}})
    result = {'utc': datetime.now(timezone.utc).isoformat(), 'cases_reproduced': cases,
              'states_reconstructed': total_states, 'models': summaries,
              'input_metrics_sha256': digest(source / 'metrics.json'),
              'input_configuration_sha256': digest(source / 'configuration.json'),
              'audit_source_sha256': digest(__file__),
              'scope': 'Post-hoc primary learned-STOP rollouts only. Native replay of recorded actions and independent query coordinates; no model loading, new policy inference, training or changed success labels.',
              'limitations': ['Canonical supervisor disagreements are not uniquely incorrect programs: equivalent computations and other valid repair paths may disagree.',
                             'Register-state eligibility does not imply in-distribution model observations: held-out desired values are also inputs.',
                             'Exclusion reasons overlap; their counts are not additive.',
                             'Retrospective teacher labels for held-out tasks are audit-only and must not become training targets or model feedback.']}
    (output / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'cases_reproduced': cases, 'states_reconstructed': total_states,
                      'output': str(output)}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.source, args.output)
