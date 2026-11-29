"""Persistent-state and learned linear recurrence regression checks."""

import unittest
from pathlib import Path

import numpy as np

from recurrent import Accumulator, LinearAccumulator, predict


class RecurrentTests(unittest.TestCase):
    def test_streaming_retains_state_for_both_architectures(self):
        root = Path(__file__).parent / 'artifacts'
        values = np.random.default_rng(1928).uniform(-0.05, 0.05, (4, 129)).astype(np.float32)
        for model_type, folder in [(Accumulator, 'recurrent'), (LinearAccumulator, 'recurrent-linear')]:
            with self.subTest(model=folder):
                model = model_type()
                model.load_weights(str(root / folder / 'accumulator.safetensors'))
                full = predict(model, values)
                chunked = predict(model, values, chunk_size=7)
                np.testing.assert_allclose(full, chunked, atol=1e-6, rtol=1e-6)
                # A fresh request starts with fresh state.
                zero = predict(model, np.zeros((4, 16), dtype=np.float32))
                self.assertLess(float(np.max(np.abs(zero))), 0.01)

    def test_learned_linear_model_extrapolates_to_long_cancellation(self):
        model = LinearAccumulator()
        model.load_weights(str(Path(__file__).parent / 'artifacts/recurrent-linear/accumulator.safetensors'))
        values = np.concatenate([np.full(128, 0.05), np.full(128, -0.05)])[None, :].astype(np.float32)
        expected = np.cumsum(values.astype(np.float64), axis=1)
        actual = predict(model, values, chunk_size=13)
        self.assertLess(float(np.max(np.abs(expected - actual))), 0.002)

    def test_rejects_empty_or_nonfinite_sequences(self):
        for values in [[], np.empty((3, 0)), [[np.nan]], [[np.inf]]]:
            with self.assertRaises(ValueError):
                predict(Accumulator(), values)


if __name__ == '__main__':
    unittest.main()
