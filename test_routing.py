"""Contract and held-out behavior checks for the learned selector/executor."""

import unittest
from pathlib import Path

import numpy as np

from routing import Executor, Selector, select, validate_demonstrations


ROOT = Path(__file__).parent


class DemonstrationValidationTests(unittest.TestCase):
    def test_accepts_reordered_noncontiguous_examples(self):
        examples = np.arange(24, dtype=np.float32).reshape(2, 4, 3) / 24
        actual = validate_demonstrations(examples[:, ::-1])
        np.testing.assert_array_equal(actual, examples[:, ::-1])
        self.assertTrue(actual.flags.c_contiguous)
        # Exercise the actual MLX boundary, not just the NumPy conversion.
        choices, _ = select(Selector(), examples[:, ::-1])
        self.assertEqual(choices.shape, (2,))

    def test_rejects_invalid_demonstrations(self):
        for examples in [np.zeros((8, 3)), np.zeros((0, 8, 3)), np.zeros((3, 0, 3)),
                         np.zeros((3, 8, 2)), np.full((3, 8, 3), np.nan),
                         np.full((3, 8, 3), 1.1)]:
            with self.subTest(shape=examples.shape):
                with self.assertRaises(ValueError):
                    validate_demonstrations(examples)


class LearnedRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executor = Executor(ROOT / 'artifacts')
        cls.selector = Selector()
        cls.selector.load_weights(str(ROOT / 'artifacts' / 'routing' / 'selector.safetensors'))
        rng = np.random.default_rng(98765)
        inputs = rng.uniform(-1, 1, (3, 16, 2))
        a, b = inputs[..., 0], inputs[..., 1]
        outputs = [np.sin(np.pi * a[0]), a[1] * b[1], np.exp(-3 * (a[2] + 1))]
        cls.bank = np.concatenate([inputs, np.array(outputs)[..., None]], axis=-1)

    def test_identifies_operations_from_numbers_and_ignores_example_order(self):
        choices, _ = select(self.selector, self.bank)
        reordered, _ = select(self.selector, self.bank[:, ::-1])
        np.testing.assert_array_equal(choices, [0, 1, 2])
        np.testing.assert_array_equal(choices, reordered)

    def test_each_selected_expert_matches_independent_reference(self):
        choices, _ = select(self.selector, self.bank)
        x = np.linspace(-1, 1, 257, dtype=np.float32)
        y = np.linspace(1, -1, 257, dtype=np.float32)
        coordinates = np.stack([x, y], axis=-1)
        references = [np.sin(np.pi * x), x * y, np.exp(-3 * (x + 1))]
        for operation, reference in enumerate(references):
            result = self.executor.run([(operation, 0, 1)], coordinates, choices)
            self.assertLess(float(np.max(np.abs(result - reference))), 0.05)

    def test_rejects_shuffled_pairs_without_changing_output_distribution(self):
        corrupted = self.bank.copy()
        corrupted[..., 2] = np.roll(corrupted[..., 2], 5, axis=1)
        choices, _ = select(self.selector, corrupted)
        np.testing.assert_array_equal(choices, [3, 3, 3])
        with self.assertRaises(ValueError):
            self.executor.run([(0, 0, 1)], [[0.1, 0.2]], choices)

    def test_operation_bank_permutation_preserves_composite(self):
        # Real branch: multiply(sin(pi*x), exp(-3*(y+1))).
        graph = [(0, 0, 1), (2, 1, 0), (1, 2, 3)]
        permutation = np.array([2, 0, 1])
        inverse = np.argsort(permutation)
        permuted_graph = [(int(inverse[op]), left, right) for op, left, right in graph]
        coordinates = np.random.default_rng(12345).uniform(-1, 1, (9, 11, 2)).astype(np.float32)
        choices, _ = select(self.selector, self.bank)
        permuted_choices, _ = select(self.selector, self.bank[permutation])
        result = self.executor.run(graph, coordinates, choices, batch_size=17)
        permuted = self.executor.run(permuted_graph, coordinates, permuted_choices, batch_size=17)
        np.testing.assert_array_equal(result, permuted)
        reference = np.sin(np.pi * coordinates[..., 0]) * np.exp(-3 * (coordinates[..., 1] + 1))
        self.assertLess(float(np.sqrt(np.mean((result - reference) ** 2))), 0.01)

    def test_batching_scalar_and_empty_inputs(self):
        choices = np.array([0, 1, 2])
        graph = [(1, 0, 1)]
        coordinates = np.random.default_rng(45).uniform(-1, 1, (41, 2)).astype(np.float32)
        normal = self.executor.run(graph, coordinates, choices)
        batched = self.executor.run(graph, coordinates, choices, batch_size=7)
        np.testing.assert_allclose(normal, batched, atol=1e-6)
        scalar = self.executor.run(graph, np.array([0.25, 0.5]), choices)
        self.assertEqual(scalar.shape, ())
        self.assertLess(abs(float(scalar) - 0.125), 0.01)
        self.assertEqual(self.executor.run(graph, np.empty((0, 2)), choices).shape, (0,))

    def test_rejects_invalid_graphs_coordinates_and_choices(self):
        for graph, coordinates, choices in [
            ([], [[0, 0]], [0]),
            ([(0, 2, 0)], [[0, 0]], [0]),  # Forward/self reference.
            ([(0, -1, 0)], [[0, 0]], [0]),
            ([(1, 0, 1)], [[0, 0]], [0]),  # Unknown descriptor.
            ([(0, 0, 1)], [[0, 0]], [3]),
            ([(0, 0, 1)], [[0, 0]], [1.5]),
            ([(0, 0, 1)], [[np.nan, 0]], [0]),
            ([(0, 0, 1)], [[1.1, 0]], [0]),
            ([(0, 0, 1)], [0, 0, 0], [0]),
        ]:
            with self.subTest(graph=graph, coordinates=coordinates, choices=choices):
                with self.assertRaises(ValueError):
                    self.executor.run(graph, coordinates, choices)


if __name__ == '__main__':
    unittest.main()
