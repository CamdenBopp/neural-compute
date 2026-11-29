"""Held-out sequence split, search and task-latent isolation checks."""

import unittest
from pathlib import Path

import numpy as np
from mlx.utils import tree_flatten

from composer import execute_candidates, search_program
from latent_program import fit_programs
from learn_composer import oracle_program, program_split
from routing import Executor


class ComposerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executor = Executor(Path(__file__).parent / 'artifacts')

    def test_adjacent_pair_holdout_covers_combinations_without_token_leakage(self):
        training, testing = program_split()
        self.assertEqual((len(training), len(testing)), (21, 18))
        forbidden = {(0, 2), (1, 0), (2, 1)}
        self.assertFalse(set(training) & set(testing))
        self.assertTrue(all(not forbidden.intersection(zip(s, s[1:])) for s in training))
        self.assertTrue(all(forbidden.intersection(zip(s, s[1:])) for s in testing))
        self.assertEqual({token for sequence in training for token in sequence}, {0, 1, 2})

    def test_search_recovers_unseen_composition_from_numbers(self):
        coordinates = np.random.default_rng(3096).uniform(-1, 1, (32, 2)).astype(np.float32)
        for sequence in [(0, 2), (1, 0), (2, 1), (0, 2, 1)]:
            support = np.column_stack([coordinates, oracle_program(sequence, coordinates)])
            inferred, residual = search_program(self.executor, support, len(sequence))
            self.assertEqual(inferred, sequence)
            self.assertLess(residual, 0.03)

    def test_parallel_candidate_execution_matches_graph_interpreter(self):
        coordinates = np.random.default_rng(7781).uniform(-1, 1, (23, 2)).astype(np.float32)
        sequences = [(0, 2, 1), (2, 1, 0), (1, 0, 2)]
        parallel = execute_candidates(self.executor, sequences, coordinates)
        for index, sequence in enumerate(sequences):
            graph = [(op, 0 if i == 0 else i + 1, 1) for i, op in enumerate(sequence)]
            expected = self.executor.run(graph, coordinates, np.array([0, 1, 2]))
            np.testing.assert_allclose(parallel[index], expected, atol=1e-6)

    def test_latent_fitting_never_updates_expert_weights(self):
        def parameters():
            return [np.array(p).copy() for model in [self.executor.sine, self.executor.multiply, self.executor.decay] for _, p in tree_flatten(model.parameters())]
        before = parameters()
        coordinates = np.random.default_rng(421).uniform(-1, 1, (8, 2))
        support = np.column_stack([coordinates, oracle_program((0, 2), coordinates)])
        result = fit_programs(self.executor, support[None, ...], 2, steps=3, restarts=2)
        self.assertEqual(result['logits'].shape, (1, 2, 2, 3))
        for a, b in zip(before, parameters()):
            np.testing.assert_array_equal(a, b)


if __name__ == '__main__':
    unittest.main()
