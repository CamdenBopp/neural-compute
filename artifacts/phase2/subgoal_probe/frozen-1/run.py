"""Frozen paired numerical hint intervention. Run from the project root."""
import gc
import hashlib
import json
from pathlib import Path

import mlx.core as mx
import numpy as np
from phase2.adaptive import AdaptiveController, choose_action
from phase2.control_env import ComputationState
from phase2.control_tasks import execute, task_splits
from phase2.goal_conditioning import permutation

root = Path(__file__).resolve().parent
original = root.parents[1] / 'exposure_training' / 'controlled-1'
plan = json.loads((original / 'plan.json').read_text())
tasks = task_splits('free')['combinations']
assert len(tasks) == 58
modes = ('final', 'oracle', 'shuffled')
for actor in plan['actors']:
    checkpoint = original / actor['id'] / 'final.safetensors'
    checksum = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    complete = json.loads((checkpoint.parent / 'complete.json').read_text())
    assert checksum == complete['checkpoint_sha256']
    model = AdaptiveController(actor['recurrent'])
    model.load_weights(str(checkpoint))
    cases = []
    for index, nodes in enumerate(tasks):
        rng = np.random.default_rng(np.random.SeedSequence([29001, actor['seed'], 1, index]))
        support = rng.uniform(-.75, .75, (16, 2))
        query = rng.uniform(-.75, .75, (512, 2))
        goals = [execute(nodes[:i+1], support) for i in range(len(nodes))]
        order = permutation(actor['seed'], 1, index)
        assert np.all(order != np.arange(len(order)))
        for mode in modes:
            state = ComputationState(support, goals[-1])
            hidden = None
            actions = []
            for i, goal in enumerate(goals):
                state.desired = {'final': goals[-1], 'oracle': goal, 'shuffled': goal[order]}[mode]
                action, hidden = choose_action(model, state, hidden)
                actions.append(action)
                state.act(*action)
                output = state.output_index if state.stopped else state.current_index
                if i == 0:
                    first_error = float(np.max(np.abs(execute(state.nodes, query, output) - execute(nodes[:1], query))))
                if state.stopped:
                    break
            final_error = float(np.max(np.abs(execute(state.nodes, query, output) - execute(nodes, query))))
            cases.append(dict(task=index, target=nodes, mode=mode, actions=actions,
                              first_error=first_error, final_error=final_error))
    dest = root / (actor['id'] + '.json')
    with dest.open('x') as stream:
        json.dump(dict(actor=actor, checkpoint_sha256=checksum, cases=cases), stream)
    del model, hidden
    gc.collect()
    mx.clear_cache()
