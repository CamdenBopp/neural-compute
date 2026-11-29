"""Canonical repair-trace imitation with strict target and state holdouts."""

import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from phase2.control_env import MAX_REGISTERS, META_FEATURES, OBSERVATION_FEATURES, SUMMARY_FEATURES, STOP, training_trace


TRACE_LENGTH = 12


def trace_batch(seed, update, tasks, topology, held_ids, batch_size=16, support=16):
    points = np.zeros((batch_size, TRACE_LENGTH, MAX_REGISTERS, support, OBSERVATION_FEATURES), dtype=np.float32)
    metadata = np.zeros((batch_size, TRACE_LENGTH, MAX_REGISTERS, META_FEATURES), dtype=np.float32)
    summary = np.zeros((batch_size, TRACE_LENGTH, SUMMARY_FEATURES), dtype=np.float32)
    actions = np.zeros((batch_size, TRACE_LENGTH), dtype=np.int32)
    left = np.zeros_like(actions)
    right = np.zeros_like(actions)
    active = np.zeros_like(actions, dtype=np.float32)
    left_mask = np.zeros_like(active)
    right_mask = np.zeros_like(active)
    statistics = {'states': 0, 'stop_labels': 0, 'undo_labels': 0, 'max_computed_depth': 0}
    for episode in range(batch_size):
        rng = np.random.default_rng(np.random.SeedSequence([seed, update, episode]))
        nodes = tasks[int(rng.integers(len(tasks)))]
        coordinates = rng.uniform(-0.75, 0.75, (support, 2))
        observations, labels = training_trace(nodes, coordinates, topology, held_ids, rng)
        if len(labels) > TRACE_LENGTH:
            raise RuntimeError('Trace does not fit the declared training time axis')
        for step, ((p, m, s), (a, l, r)) in enumerate(zip(observations, labels)):
            points[episode, step], metadata[episode, step], summary[episode, step] = p, m, s
            actions[episode, step], left[episode, step], right[episode, step] = a, l, r
            active[episode, step] = 1
            left_mask[episode, step] = topology == 'free' and (a < 4 or a == STOP)
            right_mask[episode, step] = topology == 'free' and a < 2
            statistics['states'] += 1
            statistics['stop_labels'] += a == STOP
            statistics['undo_labels'] += a == 4
            statistics['max_computed_depth'] = max(statistics['max_computed_depth'], int(round(float(s[0]) * 8)))
    return (points, metadata, summary, actions, left, right, active, left_mask, right_mask), statistics


def train_controller(model, splits, topology, seed, steps, batch_size=16):
    optimizer = optim.Adam(learning_rate=0.001)

    def loss_fn(model, points, metadata, summary, actions, left, right, active, left_mask, right_mask):
        action_logits, left_logits, right_logits = model(points, metadata, summary, actions, left)
        weights = active * mx.where(actions == STOP, 2.0, 1.0)
        action_loss = mx.sum(nn.losses.cross_entropy(action_logits, actions) * weights) / mx.maximum(mx.sum(weights), 1)
        left_loss = mx.sum(nn.losses.cross_entropy(left_logits, left) * left_mask) / mx.maximum(mx.sum(left_mask), 1)
        right_loss = mx.sum(nn.losses.cross_entropy(right_logits, right) * right_mask) / mx.maximum(mx.sum(right_mask), 1)
        return action_loss + 0.5 * left_loss + 0.5 * right_loss

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    totals = {'states': 0, 'stop_labels': 0, 'undo_labels': 0, 'max_computed_depth': 0}
    curve = []
    start = time.perf_counter()
    for update in range(steps):
        data, stats = trace_batch(seed, update, splits['training'], topology, splits['held_semantic_ids'], batch_size)
        loss, gradients = loss_and_grad(model, *[mx.array(value) for value in data])
        optimizer.update(model, gradients)
        mx.eval(model.parameters(), optimizer.state, loss)
        for key in ['states', 'stop_labels', 'undo_labels']:
            totals[key] += stats[key]
        totals['max_computed_depth'] = max(totals['max_computed_depth'], stats['max_computed_depth'])
        if update % 200 == 0 or update == steps - 1:
            curve.append({'update': update, 'loss': float(loss.item())})
            print(f'controller update {update}: loss {loss.item():.6f}', flush=True)
    validation, _ = trace_batch(seed + 91000, 0, splits['training'], topology, splits['held_semantic_ids'], 64)
    p, m, s, a, l, r, active, lm, rm = [mx.array(value) for value in validation]
    al, ll, rl = model(p, m, s, a, l)
    def accuracy(logits, labels, mask):
        return float((mx.sum((mx.argmax(logits, axis=-1) == labels) * mask) / mx.maximum(mx.sum(mask), 1)).item())
    return {'seconds': time.perf_counter() - start, 'statistics': totals,
            'loss_curve': curve,
            'independent_coordinate_teacher_forced_accuracy': {'action': accuracy(al, a, active),
                'left_given_teacher_action': accuracy(ll, l, lm) if topology == 'free' else None,
                'right_given_teacher_action_and_left': accuracy(rl, r, rm) if topology == 'free' else None},
            'task_episodes': steps * batch_size,
            'strict_trace_filters': ['no forbidden producer/consumer edge', 'no independent computed-branch join',
                                     'no held-out target semantic fingerprint in any committed state', 'computed depth <= 3'],
            'candidate_value_probes_supplied_to_model': 0,
            'external_semantic_filter_probes': 'Native fingerprint probes used to construct legal training data; not policy observations; cost included in wall time only'}
