"""Local intervention with matched recurrent history. Execute from project root."""
import gc
import hashlib
import json
from pathlib import Path

import mlx.core as mx
import numpy as np
from phase2.adaptive import AdaptiveController, choose_action
from phase2.control_env import ComputationState
from phase2.control_tasks import canonical_node, execute, task_splits
from phase2.goal_conditioning import permutation

out = Path(__file__).resolve().parent
origin = out.parents[1] / 'exposure_training' / 'controlled-1'
actors = json.loads((origin / 'plan.json').read_text())['actors']
tasks = task_splits('free')['combinations']

def force_opcode(model, state, hidden, op):
    points, meta, summary = [mx.array(x[None,None]) for x in state.observation()]
    states, registers = model.encode(points, meta, summary, hidden)
    valid = meta[...,7] > 0
    opcode = mx.array([[op]])
    left = mx.argmax(model.left_logits(states, registers, opcode, valid), axis=-1)
    right = mx.argmax(model.right_logits(states, registers, opcode, left, valid), axis=-1) if op < 2 else None
    return (op, left.item(), right.item() if right is not None else 0)

def predicted_value(prefix, action, query):
    op, left, _ = action
    if op == 4:
        return execute(prefix[:-1], query)
    if op == 5:
        return execute(prefix, query, left)
    return execute((*prefix, action), query)

for actor in actors:
    path = origin / actor['id'] / 'final.safetensors'
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    assert checksum == json.loads((path.parent/'complete.json').read_text())['checkpoint_sha256']
    model = AdaptiveController(actor['recurrent'])
    model.load_weights(str(path))
    records = []
    for idx, nodes in enumerate(tasks):
        rng = np.random.default_rng([29001,actor['seed'],1,idx])
        support = rng.uniform(-.75,.75,(16,2))
        query = rng.uniform(-.75,.75,(512,2))
        final = execute(nodes,support)
        order = permutation(actor['seed'],1,idx)
        state = ComputationState(support, final)
        hidden = None
        for i, ref in enumerate(nodes):
            desired = execute(nodes[:i+1],support)
            expected = execute(nodes[:i+1],query)
            for mode, goal in [('final',final), ('next',desired), ('shuffled',desired[order])]:
                state.desired = goal
                action, next_hidden = choose_action(model,state,hidden)
                args = force_opcode(model,state,hidden,ref[0])
                if mode == 'final':
                    history = next_hidden
                if action[0] == ref[0]:
                    assert action == args
                raw_error, forced_error = [float(np.max(np.abs(predicted_value(nodes[:i],a,query)-expected))) for a in (action,args)]
                records.append(dict(task=idx,step=i,length=len(nodes),mode=mode,ref=ref,raw=action,
                                    forced=args,raw_error=raw_error,forced_error=forced_error))
            state.act(*ref)
            hidden = history
    with (out/(actor['id']+'.json')).open('x') as stream:
        json.dump(dict(actor=actor,sha256=checksum,records=records),stream)
    del model
    gc.collect()
    mx.clear_cache()
