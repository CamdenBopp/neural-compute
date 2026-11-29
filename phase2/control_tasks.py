"""Semantic grouping and strict holdouts for adaptive computation tasks."""

import functools
import hashlib
import itertools

import numpy as np


FORBIDDEN_EDGES = {(0, 3), (1, 2), (2, 1), (3, 0)}
FINGERPRINT_COORDINATES = np.random.default_rng(1720).uniform(-0.75, 0.75, (256, 2))


def canonical_node(operation, left, right):
    if operation in [0, 1]:
        left, right = sorted((int(left), int(right)))
    else:
        right = 0
    return int(operation), int(left), int(right)


def apply_native(operation, left, right):
    if operation == 0:
        return (left + right) / 2
    if operation == 1:
        return left * right
    if operation == 2:
        return np.sin(np.pi * left)
    if operation == 3:
        return np.exp(-3 * (left + 1))
    raise ValueError('Unknown native operation')


def execute(nodes, coordinates, output=None):
    registers = [coordinates[:, 0].astype(np.float64), coordinates[:, 1].astype(np.float64)]
    for operation, left, right in nodes:
        registers.append(apply_native(operation, registers[left], registers[right]))
    output = (len(registers) - 1 if nodes else 0) if output is None else output
    return registers[output]


def parent_indices(node):
    return node[1:] if node[0] in [0, 1] else node[1:2]


def forbidden_edge(nodes):
    for node in nodes:
        for index in parent_indices(node):
            if index >= 2 and (nodes[index - 2][0], node[0]) in FORBIDDEN_EDGES:
                return True
    return False


def independent_join(nodes):
    def ancestors(index):
        if index < 2:
            return set()
        return {index} | set().union(*(ancestors(parent) for parent in parent_indices(nodes[index - 2])))

    for node in nodes:
        if node[0] not in [0, 1]:
            continue
        left, right = node[1:]
        if left >= 2 and right >= 2 and left != right:
            if left not in ancestors(right) and right not in ancestors(left):
                return True
    return False


@functools.lru_cache(maxsize=20000)
def fingerprint(nodes):
    # Empirical semantic grouping, not a formal equivalence proof.
    values = np.round(execute(nodes, FINGERPRINT_COORDINATES), 9)
    return hashlib.sha256(values.tobytes()).hexdigest()


def chain(operations, start=0):
    nodes = []
    other = 1 - start
    for i, operation in enumerate(operations):
        nodes.append(canonical_node(operation, start if i == 0 else i + 1, other))
    return tuple(nodes)


def unique_semantics(programs, excluded=()):
    used = set(excluded)
    result = []
    for nodes in sorted(set(programs)):
        identity = fingerprint(nodes)
        if identity not in used:
            result.append(nodes)
            used.add(identity)
    return result


def task_splits(topology):
    if topology not in ['chain', 'free']:
        raise ValueError('Unknown controller topology')
    training, combinations, balanced = [], [], []
    for length in [1, 2, 3]:
        for operations in itertools.product(range(4), repeat=length):
            for start in ([0] if topology == 'chain' else [0, 1]):
                nodes = chain(operations, start)
                (combinations if forbidden_edge(nodes) else training).append(nodes)
    if topology == 'free':
        for a, b, root in itertools.product(range(4), range(4), range(2)):
            reuse = (canonical_node(a, 0, 1), canonical_node(b, 2, 1), canonical_node(root, 2, 3))
            if not forbidden_edge(reuse):
                training.append(reuse)
    for a, b, root in itertools.product(range(4), range(4), range(2)):
        nodes = (canonical_node(a, 0, 1), canonical_node(b, 1, 0), canonical_node(root, 2, 3))
        if not forbidden_edge(nodes):
            balanced.append(nodes)
    training = unique_semantics(training)
    training_ids = {fingerprint(nodes) for nodes in training}
    combinations = unique_semantics(combinations, training_ids)
    balanced = unique_semantics(balanced, training_ids | {fingerprint(nodes) for nodes in combinations})
    rng = np.random.default_rng(1721)
    long = {}
    for length in [4, 6]:
        candidates = []
        while len(candidates) < 48:
            nodes = chain(tuple(int(op) for op in rng.integers(0, 4, length)))
            if not forbidden_edge(nodes):
                candidates.append(nodes)
        long[str(length)] = unique_semantics(candidates, training_ids)[:16]
    held_ids = {fingerprint(nodes) for nodes in combinations + balanced + [n for group in long.values() for n in group]}
    return {'training': training, 'combinations': combinations, 'balanced': balanced,
            'long': long, 'held_semantic_ids': held_ids,
            'fingerprint_rule': 'Rounded float64 outputs at 256 independent numeric probes; no semantic IDs are model inputs.'}


def legal_training_prefix(nodes, held_ids):
    return len(nodes) <= 3 and not forbidden_edge(nodes) and not independent_join(nodes) and fingerprint(tuple(nodes)) not in held_ids
