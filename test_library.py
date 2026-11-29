"""Independent domain and numerical reuse checks for the expanded library."""

import unittest
from pathlib import Path
from statistics import NormalDist

import numpy as np

from operator_library import PrimitiveLibrary


class LibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        artifacts = Path(__file__).parent / 'artifacts'
        cls.library = PrimitiveLibrary(artifacts / 'library', artifacts, artifacts / 'recurrent-linear')

    def test_addition_and_interpolation_broadcast(self):
        a = np.linspace(-1, 1, 41)[:, None]
        b = np.linspace(1, -1, 17)[None, :]
        actual = self.library.add(a, b)
        np.testing.assert_allclose(actual, a + b, atol=1e-5)
        fraction = np.linspace(0, 1, 17)[None, :]
        actual = self.library.interpolate(a, b, fraction)
        self.assertLess(float(np.max(np.abs(actual - (a * (1 - fraction) + b * fraction)))), 0.02)

    def test_asymmetric_convolution_uses_kernel_reversal(self):
        signal = np.random.default_rng(572).uniform(-1, 1, 1001)
        kernel = np.array([0.7, -0.2, 0.1])
        actual = self.library.convolve(signal, kernel)
        reference = np.convolve(signal, kernel, mode='valid')
        self.assertEqual(actual.shape, (999,))
        self.assertLess(float(np.max(np.abs(actual - reference))), 0.03)

    def test_noise_transform_is_deterministic_and_near_reference(self):
        latent = np.linspace(-1, 1, 1001)
        actual = self.library.normal_noise(latent)
        reference = np.array([NormalDist().inv_cdf(0.499 * x + 0.5) for x in latent])
        self.assertLess(float(np.max(np.abs(actual - reference))), 0.12)
        self.assertTrue(np.all(np.diff(actual) >= -1e-6))
        np.testing.assert_array_equal(actual, self.library.normal_noise(latent))

    def test_rotation_is_composed_from_bounded_primitives(self):
        x = np.random.default_rng(715).uniform(-1, 1, 1000)
        y = np.random.default_rng(716).uniform(-1, 1, 1000)
        turns = np.linspace(-0.5, 0.5, 1000)
        rx, ry = self.library.rotate(x, y, turns)
        angle = 2 * np.pi * turns
        self.assertLess(float(np.max(np.abs(rx - (x * np.cos(angle) - y * np.sin(angle))))), 0.05)
        self.assertLess(float(np.max(np.abs(ry - (x * np.sin(angle) + y * np.cos(angle))))), 0.05)

    def test_sampling_gradient_image_and_zero_padding(self):
        xx, yy = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(-1, 1, 17))
        image = (xx + yy) / 2
        x, y = np.meshgrid(np.linspace(-0.9, 0.9, 23), np.linspace(-0.9, 0.9, 23))
        actual = self.library.sample_image(image, x, y)
        self.assertLess(float(np.max(np.abs(actual - (x + y) / 2))), 0.02)
        np.testing.assert_array_equal(self.library.sample_image(image, [2, -2], [0, 0]), [0, 0])

    def test_integration_preserves_state(self):
        increments = np.random.default_rng(771).uniform(-0.05, 0.05, 256)
        actual = self.library.integrate(increments, chunk_size=13)
        self.assertLess(float(np.max(np.abs(actual - np.cumsum(increments)))), 0.002)

    def test_rejects_out_of_domain_values(self):
        for operation in [lambda: self.library.add(1.1, 0), lambda: self.library.interpolate(0, 1, -0.1),
                          lambda: self.library.normal_noise(np.nan), lambda: self.library.convolve([0, 0], [0, 0, 0]),
                          lambda: self.library.convolve([0, 0, 0], [0, 0]), lambda: self.library.integrate([0.06])]:
            with self.assertRaises(ValueError):
                operation()


if __name__ == '__main__':
    unittest.main()
