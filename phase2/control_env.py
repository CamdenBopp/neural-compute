"""Numerical working memory, revision and observations with no target program."""

import numpy as np

from phase2.control_tasks import apply_native, canonical_node, legal_training_prefix


UNDO, STOP, START = 4, 5, 6
MAX_REGISTERS = 10
OBSERVATION_FEATURES = 6
META_FEATURES = 8
SUMMARY_FEATURES = 11


class ComputationState:
    def __init__(self, coordinates, desired, topology='free', budget=24):
        self.coordinates = np.asarray(coordinates, dtype=np.float64)
        self.desired = np.asarray(desired, dtype=np.float64)
        if self.coordinates.ndim != 2 or self.coordinates.shape[1] != 2 or self.desired.shape != (len(self.coordinates),):
            raise ValueError('Require coordinate pairs and one desired output per pair')
        if not np.all(np.isfinite(self.coordinates)) or not np.all(np.isfinite(self.desired)):
            raise ValueError('Task observations must be finite')
        if topology not in ['chain', 'free'] or budget < 1:
            raise ValueError('Invalid topology or inference budget')
        self.topology, self.budget = topology, budget
        self.registers = [self.coordinates[:, 0].copy(), self.coordinates[:, 1].copy()]
        self.nodes = []
        self.last_action, self.last_left, self.last_right = START, 0, 0
        self.steps, self.undos, self.native_operations = 0, 0, 0
        self.stopped, self.output_index = False, 0

    @property
    def current_index(self):
        return len(self.registers) - 1 if self.nodes else 0

    def action_mask(self, training=False):
        capacity = 3 if training else MAX_REGISTERS - 2
        return np.array([len(self.nodes) < capacity] * 4 + [bool(self.nodes), True])

    def node_for(self, operation, left=0, right=0):
        if self.topology == 'chain':
            left, right = self.current_index, 1
        if not 0 <= left < len(self.registers) or not 0 <= right < len(self.registers):
            raise ValueError('Operand references must be available registers')
        return canonical_node(operation, left, right)

    def act(self, action, left=0, right=0):
        if self.stopped or self.steps >= self.budget:
            raise ValueError('This computation has already terminated or exhausted its budget')
        if not isinstance(action, (int, np.integer)) or not 0 <= action < 6 or not self.action_mask()[action]:
            raise ValueError('Action is invalid in the current memory state')
        if action < 4:
            node = self.node_for(action, left, right)
            value = apply_native(node[0], self.registers[node[1]], self.registers[node[2]])
            self.nodes.append(node)
            self.registers.append(value)
            self.last_left, self.last_right = node[1:]
            self.native_operations += 1
        elif action == UNDO:
            self.nodes.pop()
            self.registers.pop()
            self.undos += 1
            self.last_left = self.last_right = 0
        else:
            if self.topology == 'free':
                if not 0 <= left < len(self.registers):
                    raise ValueError('Stop must select an available output register')
                self.output_index = left
            else:
                self.output_index = self.current_index
            self.stopped = True
            self.last_left, self.last_right = self.output_index, 0
        self.last_action = int(action)
        self.steps += 1

    def observation(self):
        count, samples = len(self.registers), len(self.desired)
        points = np.zeros((MAX_REGISTERS, samples, OBSERVATION_FEATURES), dtype=np.float32)
        metadata = np.zeros((MAX_REGISTERS, META_FEATURES), dtype=np.float32)
        for index, value in enumerate(self.registers):
            delta = value - self.desired
            points[index] = np.stack([value, self.coordinates[:, 0], self.coordinates[:, 1], self.desired, delta, delta ** 2], axis=-1)
            origin = index if index < 2 else self.nodes[index - 2][0] + 2
            metadata[index, origin] = 1
            metadata[index, 6] = index == self.current_index
            metadata[index, 7] = 1
        summary = np.r_[len(self.nodes) / 8, self.steps / 32, np.eye(7)[self.last_action],
                        self.last_left / 9, self.last_right / 9].astype(np.float32)
        return points, metadata, summary

    def best_support_register(self):
        errors = [float(np.mean((value - self.desired) ** 2)) for value in self.registers]
        index = int(np.argmin(errors))
        return index, errors[index]


def teacher_action(state, target_nodes):
    # This supervisor is for training labels only, never for learned inference.
    if state.topology == 'free':
        index, error = state.best_support_register()
    else:
        index = state.current_index
        error = float(np.mean((state.registers[index] - state.desired) ** 2))
    if error < 1e-12:
        return STOP, index, 0
    prefix = tuple(state.nodes)
    if len(prefix) > len(target_nodes) or prefix != tuple(target_nodes[:len(prefix)]):
        return UNDO, 0, 0
    if len(prefix) == len(target_nodes):
        return UNDO, 0, 0
    return target_nodes[len(prefix)]


def wrong_proposal(state, correct, held_ids, rng):
    candidates = []
    registers = len(state.registers)
    for operation in range(4):
        pairs = [(state.current_index, 1)] if state.topology == 'chain' else [(int(rng.integers(registers)), int(rng.integers(registers))) for _ in range(6)]
        for left, right in pairs:
            node = state.node_for(operation, left, right)
            if node != canonical_node(*correct) and legal_training_prefix(tuple(state.nodes) + (node,), held_ids):
                candidates.append(node)
    return candidates[int(rng.integers(len(candidates)))] if candidates else None


def training_trace(nodes, coordinates, topology, held_ids, rng, corruption_probability=0.35):
    from phase2.control_tasks import execute
    state = ComputationState(coordinates, execute(nodes, coordinates), topology, budget=12)
    observations, labels = [], []
    while not state.stopped and state.steps < state.budget:
        correct = teacher_action(state, nodes)
        observations.append(state.observation())
        labels.append(correct)
        if correct[0] < 4 and rng.random() < corruption_probability:
            wrong = wrong_proposal(state, correct, held_ids, rng)
            if wrong is not None:
                state.act(*wrong)
                observations.append(state.observation())
                labels.append(teacher_action(state, nodes))
                state.act(UNDO)
        state.act(*correct)
        if not legal_training_prefix(tuple(state.nodes), held_ids):
            raise RuntimeError('A held-out composition or structure entered a training trace')
    if not state.stopped:
        raise RuntimeError('Canonical repair trace did not terminate within its training budget')
    return observations, labels
