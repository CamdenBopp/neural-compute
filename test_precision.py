"""Precision, differentiability and target-free inference regression checks."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import mlx.core as mx
import numpy as np

from precision import StructuredExecutor, StructuredLibrary, load_operator
from primitives import oscillate
from train_library import bilinear_oracle


ROOT = Path(__file__).parent


class PrecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executor = StructuredExecutor(ROOT / 'artifacts/precision')
        cls.library = StructuredLibrary(ROOT / 'artifacts/precision')

    def test_sine_accuracy_and_periodic_seam(self):
        phase = np.linspace(-0.5, 0.5, 20001)
        actual = oscillate(self.executor.sine, phase)
        self.assertLess(float(np.max(np.abs(actual - np.sin(2 * np.pi * phase)))), 2e-6)
        seam = abs(float(oscillate(self.executor.sine, 0.5 - 1e-8)) - float(oscillate(self.executor.sine, -0.5)))
        self.assertLess(seam, 2e-6)

    def test_input_gradients_remain_meaningful(self):
        coordinates = np.linspace(-0.49, 0.49, 1001).astype(np.float32)[:, None]
        gradient = mx.grad(lambda x: mx.sum(self.executor.sine(x)))(mx.array(coordinates))
        expected = 2 * np.pi * np.cos(2 * np.pi * coordinates[:, 0].astype(np.float64))
        self.assertLess(float(np.max(np.abs(np.array(gradient)[:, 0] - expected))), 0.001)

    def test_noise_quantile_preserves_order_on_dense_grid(self):
        values = self.library.normal_noise(np.linspace(-1, 1, 20001))
        self.assertGreaterEqual(float(np.min(np.diff(values))), -1e-6)

    def test_eight_stage_composition_retains_precision(self):
        coordinates = np.random.default_rng(9891).uniform(-1, 1, (4096, 2)).astype(np.float32)
        graph = [(0, 0 if i == 0 else i + 1, 1) for i in range(8)]
        expected = coordinates[:, 0].astype(np.float64)
        for _ in range(8):
            expected = np.sin(np.pi * expected)
        actual = self.executor.run(graph, coordinates, np.array([0, 1, 2]))
        self.assertLess(float(np.sqrt(np.mean((actual - expected) ** 2))), 0.001)
        self.assertLess(float(np.max(np.abs(actual - expected))), 0.01)

    def test_image_rotation_uses_same_coordinate_and_sampling_adapters(self):
        from PIL import Image
        source = np.array(Image.open(ROOT / 'artifacts/pattern.png').convert('L'), dtype=np.float32) / 127.5 - 1
        xx, yy = np.meshgrid(np.linspace(-1, 1, 256), np.linspace(-1, 1, 256))
        angle = np.pi / 6
        expected = bilinear_oracle(source, xx * np.cos(angle) - yy * np.sin(angle), xx * np.sin(angle) + yy * np.cos(angle))
        x, y = self.library.rotate(xx, yy, 1 / 12)
        actual = self.library.sample_image(source, x, y)
        self.assertLess(float(np.sqrt(np.mean((actual - expected) ** 2))), 0.0001)

    def test_loaded_inference_never_calls_analytic_target_functions(self):
        coordinates = np.array([[0.2, -0.3], [-0.8, 0.5]], dtype=np.float32)
        expected = np.exp(-3 * (np.sin(np.pi * coordinates[:, 0].astype(np.float64)) + 1))
        with patch('numpy.sin', side_effect=AssertionError('analytic sine called')), \
             patch('numpy.exp', side_effect=AssertionError('analytic exponential called')), \
             patch('numpy.cos', side_effect=AssertionError('analytic cosine called')):
            actual = self.executor.run([(0, 0, 1), (2, 2, 1)], coordinates, np.array([0, 1, 2]))
            self.library.rotate(coordinates[:, 0], coordinates[:, 1], 0.12)
        np.testing.assert_allclose(actual, expected, atol=1e-5)

    def test_rejects_unknown_profile_version(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'artifacts') as directory:
            path = Path(directory)
            (path / 'profile.json').write_text(json.dumps({'profile': 'fixed_features_and_bilinear', 'width': 256, 'version': 999}))
            with self.assertRaises(ValueError):
                load_operator(path, 'compute')


if __name__ == '__main__':
    unittest.main()
