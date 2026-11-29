"""Learned state-policy contracts and independent beam-residual verification."""

import unittest
from pathlib import Path

import numpy as np

from controller import decode, load_controller
from learn_composer import oracle_program
from precision import StructuredExecutor
from train_controller import execute_sequence


ROOT = Path(__file__).parent


class ControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executor = StructuredExecutor(ROOT / 'artifacts/precision')
        cls.controller = load_controller(ROOT / 'artifacts/controller')

    def test_single_primitives_are_identified_from_support(self):
        coordinates = np.random.default_rng(8912).uniform(-1, 1, (32, 2)).astype(np.float32)
        for token in range(3):
            support = np.column_stack([coordinates, oracle_program((token,), coordinates)])
            decoded = decode(self.controller, self.executor, support, 1)
            self.assertEqual(decoded['top_policy_program'], (token,))

    def test_verified_residual_is_from_the_actual_selected_program(self):
        coordinates = np.random.default_rng(8491).uniform(-1, 1, (32, 2)).astype(np.float32)
        support = np.column_stack([coordinates, oracle_program((0, 2, 1), coordinates)])
        decoded = decode(self.controller, self.executor, support, 3, beam_width=2)
        selected = decoded['verified_beam_program']
        actual = execute_sequence(self.executor, selected, coordinates)
        residual = float(np.sqrt(np.mean((actual - support[:, 2]) ** 2)))
        self.assertAlmostEqual(residual, decoded['verified_support_rmse'], delta=1e-6)
        self.assertEqual(decoded['expanded_candidate_edges'], 15)
        self.assertEqual(len(decoded['final_beam']), 2)
        self.assertIn(selected, decoded['final_beam'])

    def test_greedy_decoding_never_uses_final_residual_to_change_the_program(self):
        coordinates = np.random.default_rng(4921).uniform(-1, 1, (16, 2)).astype(np.float32)
        support = np.column_stack([coordinates, oracle_program((1, 0), coordinates)])
        decoded = decode(self.controller, self.executor, support, 2, beam_width=1)
        self.assertEqual(decoded['top_policy_program'], decoded['verified_beam_program'])
        self.assertEqual(decoded['expanded_candidate_edges'], 6)

    def test_invalid_lengths_beams_and_demonstrations_are_rejected(self):
        support = np.zeros((16, 3))
        for length, width in [(0, 2), (9, 2), (2, 0), (2, 9), (2.5, 2)]:
            with self.assertRaises(ValueError):
                decode(self.controller, self.executor, support, length, width)
        with self.assertRaises(ValueError):
            decode(self.controller, self.executor, np.full((16, 3), np.nan), 2)


if __name__ == '__main__':
    unittest.main()
