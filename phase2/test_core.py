"""Experimental-validity contracts for shared computation studies."""

import unittest

import mlx.core as mx
import numpy as np
from mlx.utils import tree_flatten

from phase2.benchmark import execute_graph, graph_reference, graph_suite, numerical_sets
from phase2.common import verify_baselines
from phase2.core import HardRoutedCore, MODELS, NativeCore, RoutedNativeCore, oracle_values, predict
from phase2.core_experiment import batch
from phase2.transfer_experiment import updates


class CoreStudyTests(unittest.TestCase):
    def test_capacity_comparison_remains_within_five_percent(self):
        counts = [sum(p.size for _, p in tree_flatten(MODELS[name]().parameters()))
                  for name in ['independent_mlp', 'shared_mlp', 'soft_moe']]
        self.assertLess(max(counts) / min(counts), 1.05)

    def test_balanced_reproducible_training_and_disjoint_extrapolation_ranges(self):
        first = batch(np.random.default_rng(101))
        second = batch(np.random.default_rng(101))
        for a, b in zip(first, second):
            np.testing.assert_array_equal(np.array(a), np.array(b))
        self.assertEqual(np.bincount(np.array(first[1])).tolist(), [64, 64, 64, 64])
        self.assertTrue(np.all(np.abs(np.array(first[0])) <= 1))
        outside = numerical_sets()['range_extrapolation']
        self.assertTrue(np.all(np.abs(outside) >= 1))
        self.assertTrue(np.all(np.abs(outside) <= 2))

    def test_native_control_matches_independent_float64_reference(self):
        coordinates = np.random.default_rng(7721).uniform(-2, 2, (2048, 2)).astype(np.float32)
        for operation in range(4):
            actual = predict(NativeCore(), coordinates, np.full(len(coordinates), operation, dtype=np.int32))
            np.testing.assert_allclose(actual, oracle_values(coordinates)[:, operation], atol=1e-5, rtol=1e-6)

    def test_no_silent_clipping_in_extrapolation(self):
        actual = predict(NativeCore(), [[1.5, 1.3]], np.array([0]))
        self.assertAlmostEqual(float(actual[0]), 1.4, delta=1e-6)

    def test_hard_router_uses_learned_gate_instead_of_supplied_code_directly(self):
        model = RoutedNativeCore()
        permutation = np.array([2, 0, 3, 1])
        weights = np.full((4, 4), -12, dtype=np.float32)
        weights[permutation, np.arange(4)] = 12
        model.gate.weight = mx.array(weights)
        model.gate.bias = mx.zeros(4)
        coordinates = np.array([[0.2, -0.4], [-0.1, 0.8], [0.7, 0.2], [-0.6, 0.1]], dtype=np.float32)
        actual = predict(HardRoutedCore(model), coordinates, np.arange(4))
        expected = oracle_values(coordinates)[np.arange(4), permutation]
        np.testing.assert_allclose(actual, expected, atol=1e-6)

    def test_graphs_have_valid_dependencies_and_native_execution(self):
        model = NativeCore()
        coordinates = np.random.default_rng(771).uniform(-1, 1, (64, 2)).astype(np.float32)
        graphs = graph_suite()
        self.assertEqual(len([g for g in graphs if g['family'] == 'all_two_operation_combinations']), 16)
        for graph in graphs:
            for i, (operation, left, right) in enumerate(graph['nodes']):
                self.assertTrue(0 <= operation < 4)
                self.assertTrue(0 <= left < i + 2 and 0 <= right < i + 2)
            actual = execute_graph(model, graph['nodes'], coordinates)
            expected = graph_reference(graph['nodes'], coordinates)
            self.assertLess(float(np.sqrt(np.mean((actual - expected) ** 2))), 0.001)

    def test_independent_experts_provide_a_no_transfer_control(self):
        mx.random.seed(101)
        model = MODELS['independent_mlp']()
        coordinates = np.random.default_rng(718).uniform(-1, 1, (64, 2)).astype(np.float32)
        before = [predict(model, coordinates, np.full(64, op, dtype=np.int32)) for op in [1, 2, 3]]
        updates(model, np.random.default_rng(191), (0,), 16, 3)
        after = [predict(model, coordinates, np.full(64, op, dtype=np.int32)) for op in [1, 2, 3]]
        for a, b in zip(before, after):
            np.testing.assert_array_equal(a, b)

    def test_legacy_baselines_remain_unchanged(self):
        self.assertEqual(verify_baselines()['verified_files'], 703)

    def test_invalid_conditioning_is_rejected(self):
        for coordinates, labels in [([[0, 0]], [4]), ([[0, 0]], [0.5]), ([[np.nan, 0]], [0]), ([[0, 0]], [])]:
            with self.assertRaises(ValueError):
                predict(NativeCore(), coordinates, np.array(labels))


if __name__ == '__main__':
    unittest.main()
