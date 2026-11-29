"""Validity checks for benchmark enumeration and adaptive computation control."""

import unittest
from unittest.mock import patch

import mlx.core as mx
import numpy as np
from mlx.utils import tree_flatten

from phase2.adaptive import AdaptiveController, choose_action
from phase2.control_audit import behavior_bank, enumerate_programs
from phase2.control_experiment import rollout
from phase2.control_env import ComputationState, STOP, UNDO, training_trace
from phase2.control_tasks import canonical_node, execute, fingerprint, task_splits
from phase2.control_training import train_controller


class AdaptiveValidityTests(unittest.TestCase):
    def test_absent_operand_labels_are_reported_as_not_applicable(self):
        metrics = train_controller(AdaptiveController(False), task_splits('chain'), 'chain', 101, 1, 2)
        accuracy = metrics['independent_coordinate_teacher_forced_accuracy']
        self.assertIsNone(accuracy['left_given_teacher_action'])
        self.assertIsNone(accuracy['right_given_teacher_action_and_left'])
        self.assertTrue(0 <= accuracy['action'] <= 1)

    def test_rollout_never_substitutes_oracle_stopping_in_learned_mode(self):
        coordinates = np.array([[.2, .3], [-.4, .5]])
        desired = coordinates[:, 0] * coordinates[:, 1]
        with patch('phase2.control_experiment.choose_action', return_value=((1, 0, 1), None)):
            learned = rollout(None, coordinates, desired, 'free', 'learned_stop', budget=3)
            oracle = rollout(None, coordinates, desired, 'free', 'oracle_stop', budget=3)
            fixed = rollout(None, coordinates, desired, 'free', 'supplied_length', supplied_length=2, budget=3)
        self.assertEqual(learned['first_support_success_step'], 1)
        self.assertEqual(learned['native_operations'], 3)
        self.assertTrue(learned['budget_exhausted'])
        self.assertIsNone(learned['output_register'])
        self.assertEqual(oracle['native_operations'], 1)
        self.assertTrue(oracle['external_stop'])
        self.assertEqual(fixed['native_operations'], 2)

    def test_bounded_enumeration_includes_both_zero_operation_outputs(self):
        candidates = enumerate_programs()
        self.assertEqual(len(candidates), 5232)
        self.assertEqual([sum(len(c.nodes) == k for c in candidates) for k in range(4)], [2, 10, 180, 5040])
        coordinates = np.array([[.1, .7], [-.4, .2]])
        np.testing.assert_array_equal(behavior_bank(candidates[:2], coordinates), coordinates.T)
        for c in candidates:
            for i, (op, left, right) in enumerate(c.nodes):
                self.assertLess(left, i + 2)
                self.assertLess(right, i + 2)
                self.assertEqual((op, left, right), canonical_node(op, left, right))

    def test_matched_memory_capacity_and_sequence_execution(self):
        counts = []
        rng = np.random.default_rng(4201)
        batch, steps = 2, 4
        points = mx.array(rng.normal(size=(batch, steps, 10, 8, 6)).astype(np.float32))
        metadata = np.zeros((batch, steps, 10, 8), dtype=np.float32)
        metadata[:, :, :3, 7] = 1
        metadata[:, :, 2, 6] = 1
        metadata = mx.array(metadata)
        summary = mx.array(rng.normal(size=(batch, steps, 11)).astype(np.float32))
        for recurrent in [True, False]:
            model = AdaptiveController(recurrent)
            counts.append(sum(p.size for _, p in tree_flatten(model.parameters())))
            full, _ = model.encode(points, metadata, summary)
            state, individual = None, []
            for i in range(steps):
                value, _ = model.encode(points[:, i:i+1], metadata[:, i:i+1], summary[:, i:i+1], state)
                state = value[:, -1]
                individual.append(value)
            np.testing.assert_allclose(np.array(full), np.array(mx.concatenate(individual, axis=1)), atol=1e-6)
        self.assertEqual(counts, [67687, 67687])

    def test_register_reordering_equivariance_with_neutral_index_summary(self):
        rng = np.random.default_rng(711)
        state = ComputationState(rng.uniform(-.75, .75, (8, 2)), np.zeros(8))
        state.act(1, 0, 1)
        state.act(2, 2)
        p, m, s = state.observation()
        # Pointers in the summary intentionally name positions; neutralize them
        # here to isolate the value-store encoder's permutation contract.
        s[-2:] = 0
        permutation = np.array([3, 0, 2, 1, 4, 5, 6, 7, 8, 9])
        model = AdaptiveController(False)
        arguments = [mx.array(v[None, None]) for v in [p, m, s]]
        encoded, registers = model.encode(*arguments)
        shuffled, reordered = model.encode(mx.array(p[permutation][None, None]), mx.array(m[permutation][None, None]), arguments[2])
        np.testing.assert_allclose(np.array(encoded), np.array(shuffled), atol=1e-6)
        valid, shuffled_valid = arguments[1][..., 7] > 0, mx.array(m[permutation][None, None, :, 7]) > 0
        a = mx.array([[1]])
        scores = model.left_logits(encoded, registers, a, valid)
        reordered_scores = model.left_logits(shuffled, reordered, a, shuffled_valid)
        np.testing.assert_allclose(np.array(scores)[..., permutation], np.array(reordered_scores), atol=1e-6)

    def test_stop_is_a_policy_decision_without_goal_check_fallback(self):
        model = AdaptiveController(False)
        model.actions.weight = mx.zeros_like(model.actions.weight)
        model.actions.bias = mx.array([-20., -20., -20., -20., -20., 20.])
        state = ComputationState(np.array([[.1, .2], [.3, .4]]), np.array([9., 9.]))
        action, _ = choose_action(model, state)
        self.assertEqual(action[0], STOP)
        state.act(*action)
        self.assertTrue(state.stopped)
        self.assertGreater(np.max(np.abs(state.registers[state.output_index] - state.desired)), 8)
        # A budget is a cap, not an implicit STOP or oracle-correct answer.
        short = ComputationState(np.array([[.1, .2]]), np.array([9.]), budget=1)
        short.act(1, 0, 1)
        self.assertFalse(short.stopped)
        with self.assertRaises(ValueError):
            short.act(STOP)

    def test_revision_pops_registers_and_retains_executed_work_count(self):
        state = ComputationState(np.array([[.2, .3]]), np.array([.06]))
        state.act(2, 0)
        state.act(UNDO)
        self.assertEqual(state.nodes, [])
        self.assertEqual(len(state.registers), 2)
        state.act(1, 0, 1)
        state.act(STOP, 2)
        self.assertEqual(state.native_operations, 2)
        self.assertEqual(state.steps, 4)
        self.assertEqual(state.undos, 1)
        np.testing.assert_allclose(state.registers[state.output_index], [.06])

    def test_teacher_targets_are_not_in_runtime_environment(self):
        state = ComputationState(np.array([[.2, .3]]), np.array([.06]))
        self.assertFalse(hasattr(state, 'target_nodes'))
        self.assertFalse(hasattr(state, 'target_length'))
        self.assertFalse(hasattr(state, 'reference_program'))

    def test_strict_training_semantics_and_trace_termination(self):
        rng = np.random.default_rng(817)
        for topology in ['chain', 'free']:
            splits = task_splits(topology)
            self.assertFalse({fingerprint(p) for p in splits['training']} & splits['held_semantic_ids'])
            for nodes in splits['training']:
                observations, labels = training_trace(nodes, rng.uniform(-.75, .75, (16, 2)), topology,
                                                       splits['held_semantic_ids'], rng, 1.)
                self.assertEqual(len(observations), len(labels))
                self.assertEqual(labels[-1][0], STOP)
                self.assertNotIn(STOP, [x[0] for x in labels[:-1]])

    def test_same_native_graph_executes_without_wrapping_or_clipping(self):
        coordinates = np.array([[1.2, 1.4], [-1.3, 1.5]])
        nodes = ((0, 0, 1), (1, 1, 2))
        expected = ((coordinates[:, 0] + coordinates[:, 1]) / 2) * coordinates[:, 1]
        np.testing.assert_array_equal(execute(nodes, coordinates), expected)
        self.assertGreater(expected[0], 1)


if __name__ == '__main__':
    unittest.main()
