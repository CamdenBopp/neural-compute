"""Budgeted native search, optionally ordered by frozen H1 policy probabilities.

The search/stop policy is explicit software. No learned STOP/UNDO claim applies.
"""
import copy
from dataclasses import dataclass
import heapq
import math
import numpy as np

from phase2.control_env import ComputationState
from phase2.control_tasks import canonical_node


def actions(registers):
    result = []
    for operation in range(4):
        if operation < 2:
            result.extend((operation, left, right) for left in range(registers)
                          for right in range(left, registers))
        else:
            result.extend((operation, left, 0) for left in range(registers))
    return result


def canonical_probabilities(operation, left, right):
    """Sum both ordered operand assignments for commutative operations."""
    count = left.shape[1]
    probabilities = {}
    for op in range(4):
        for a in range(count):
            if op >= 2:
                probabilities[(op, a, 0)] = float(operation[op] * left[op, a])
            else:
                for b in range(count):
                    node = canonical_node(op, a, b)
                    probabilities[node] = probabilities.get(node, 0.) + float(operation[op] * left[op, a] * right[op, a, b])
    if set(probabilities) != set(actions(count)) or abs(sum(probabilities.values()) - 1.) > 1e-5:
        raise ValueError('Conditional append probabilities do not form a canonical distribution')
    return probabilities


class NeuralPrior:
    def __init__(self, model):
        self.model = model
        self.encodes = 0

    def score(self, state, hidden):
        import mlx.core as mx
        p, m, s = [mx.array(value[None, None, ...]) for value in state.observation()]
        encoded, registers = self.model.encode(p, m, s, hidden)
        # Condition on appending an operation. STOP and UNDO are not search
        # actions; matching support examples supplies the explicit stop rule.
        operation = np.array(mx.softmax(self.model.actions(encoded)[0, 0, :4]))
        n = len(state.registers)
        repeat = lambda x, count: mx.repeat(x, count, axis=0)
        all_ops = mx.array(np.arange(4)[:, None], dtype=mx.int32)
        left = self.model.left_logits(repeat(encoded, 4), repeat(registers, 4), all_ops,
                                      repeat(m[..., 7] > 0, 4))
        left = np.array(mx.softmax(left, axis=-1))[:, 0, :n]
        binary = mx.array(np.repeat(np.arange(2), n)[:, None], dtype=mx.int32)
        operands = mx.array(np.tile(np.arange(n), 2)[:, None], dtype=mx.int32)
        right = self.model.right_logits(repeat(encoded, 2*n), repeat(registers, 2*n),
                                        binary, operands, repeat(m[..., 7] > 0, 2*n))
        right = np.array(mx.softmax(right, axis=-1))[:, 0, :n].reshape(2, n, n)
        mx.eval(encoded)
        self.encodes += 1
        return canonical_probabilities(operation, left, right), encoded[:, -1, :]


@dataclass
class Node:
    state: ComputationState
    hidden: object
    log_probability: float
    residual: float
    serial: int


def search(coordinates, desired, policy='uniform', *, prior=None, budgets=(64, 256),
           depth=3, tolerance=1e-7, trace=None):
    if policy not in ['uniform', 'residual', 'neural'] or policy == 'neural' and prior is None:
        raise ValueError('Choose a native order or supply a frozen neural prior')
    if not budgets or any(b < 1 for b in budgets) or list(budgets) != sorted(set(budgets)):
        raise ValueError('Budgets must be positive, distinct and increasing')
    if not 1 <= depth <= 8:
        raise ValueError('Search depth outside provided memory capacity')
    coordinates = np.asarray(coordinates, dtype=np.float64)
    desired = np.asarray(desired, dtype=np.float64)
    state = ComputationState(coordinates, desired, 'free', budget=24)
    frontier = []
    calls = 0
    serial = 0
    encodes_before = prior.encodes if prior else 0
    best = float('inf')
    found = None
    snapshots = {}

    def priority(node):
        rank = len(node.state.nodes) if policy == 'uniform' else node.residual if policy == 'residual' else -node.log_probability
        return rank, node.serial

    def push(node):
        if len(node.state.nodes) < depth:
            heapq.heappush(frontier, (*priority(node), node))

    def snapshot():
        return {'support_match': found is not None, 'native_primitive_calls': calls,
                'neural_state_encodes': (prior.encodes - encodes_before) if prior else 0,
                'best_support_max_absolute_error': best,
                'nodes': [list(n) for n in found[0]] if found else None,
                'output_register': found[1] if found else None}

    for output in [0, 1]:
        error = float(np.max(np.abs(state.registers[output] - desired)))
        best = min(best, error)
        if error <= tolerance:
            found = ((), output)
            break
    push(Node(state, None, 0., float(np.mean((state.registers[0]-desired)**2)), 0))
    while frontier and calls < max(budgets) and found is None:
        *_, parent = heapq.heappop(frontier)
        candidates = actions(len(parent.state.registers))
        hidden = None
        probabilities = None
        if policy == 'neural':
            probabilities, hidden = prior.score(parent.state, parent.hidden)
            candidates.sort(key=lambda action: (-probabilities[action], action))
        for action in candidates:
            if calls >= max(budgets):
                break
            child = copy.copy(parent.state)
            child.registers = list(parent.state.registers)
            child.nodes = list(parent.state.nodes)
            child.act(*action)  # Exactly one new native primitive evaluation.
            calls += 1
            serial += 1
            error = float(np.max(np.abs(child.registers[-1] - desired)))
            best = min(best, error)
            log_probability = parent.log_probability + (math.log(max(probabilities[action], 1e-30)) if probabilities else 0.)
            node = Node(child, hidden, log_probability,
                        float(np.mean((child.registers[-1]-desired)**2)), serial)
            if trace is not None:
                trace({'native_call':calls,'nodes':[list(n) for n in child.nodes],
                       'parent_nodes':[list(n) for n in parent.state.nodes],
                       'action':list(action),'support_max_error':error,
                       'cumulative_log_prior':log_probability if probabilities else None})
            if error <= tolerance:
                found = (tuple(child.nodes), len(child.registers)-1)
            else:
                push(node)
            if calls in budgets:
                snapshots[calls] = snapshot()
            if found is not None:
                break
    final = snapshot()
    for budget in budgets:
        if budget not in snapshots:
            snapshots[budget] = dict(final)
    return {'policy':policy,'budgets':snapshots,'search_depth':depth,
            'frontier_exhausted':not frontier and found is None,
            'stop':'first_support_match' if found else 'budget_or_grammar_exhausted',
            'scope':'Explicit bounded search over native operations. No target program, query examples, learned STOP or revision policy is used.'}
