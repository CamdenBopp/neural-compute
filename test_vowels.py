"""Periodic waveform reconstruction and synthesized audio structure checks."""

import json
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

from primitives import load_model
from train_vowels import periodic_targets
from vowel_synthesis import TOKENS, make_voice, predict_waveforms, render_tokens


ROOT = Path(__file__).parent


class VowelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sine = load_model(ROOT / 'artifacts/compute.safetensors')
        cls.voice = make_voice()
        cls.voice.load_weights(str(ROOT / 'artifacts/vowels/vowel-head.safetensors'))
        cls.corpus = json.loads((ROOT / 'artifacts/speech-teacher/corpus.json').read_text())

    def test_teacher_cycles_are_reconstructed_at_new_coordinates(self):
        phase = np.random.default_rng(9102).uniform(0, 1, 317)
        actual = predict_waveforms(self.sine, self.voice, phase)
        reference = periodic_targets(self.corpus, phase)
        self.assertEqual(actual.shape, (317, len(TOKENS)))
        self.assertLess(float(np.sqrt(np.mean((actual - reference) ** 2))), 0.03)
        np.testing.assert_allclose(actual, predict_waveforms(self.sine, self.voice, phase + 7), atol=1e-5)

    def test_audio_timing_and_requested_periodicity(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'artifacts') as directory:
            manifest = render_tokens(['ah', 'ee'], Path(directory), directory=ROOT / 'artifacts/vowels',
                                     primitives=ROOT / 'artifacts', library=ROOT / 'artifacts/library',
                                     pitch=180, duration=0.1)
            with wave.open(str(Path(directory) / 'vowels.wav')) as stream:
                self.assertEqual((stream.getnchannels(), stream.getsampwidth(), stream.getframerate(), stream.getnframes()),
                                 (1, 2, 44100, 11025))
                audio = np.frombuffer(stream.readframes(stream.getnframes()), dtype='<i2').astype(np.float64)
            lag = 245  # Exactly 44100 / 180.
            first = audio[1000:3000]
            second = audio[1000 + lag:3000 + lag]
            similarity = float(np.dot(first, second) / np.sqrt(np.dot(first, first) * np.dot(second, second)))
            self.assertGreater(similarity, 0.99)
            self.assertEqual(manifest['samples'], 11025)

    def test_rejects_unsupported_tokens_and_pitches(self):
        for tokens, pitch, duration in [(['hello'], 180, 0.3), ([], 180, 0.3), (['ah'], 600, 0.3), (['ah'], 180, 0.01)]:
            with self.assertRaises(ValueError):
                render_tokens(tokens, ROOT / 'artifacts/invalid-render', directory=ROOT / 'artifacts/vowels',
                              primitives=ROOT / 'artifacts', library=ROOT / 'artifacts/library', pitch=pitch, duration=duration)


if __name__ == '__main__':
    unittest.main()
