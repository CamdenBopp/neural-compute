"""Held-out intent, strict numeric parsing and generated media checks."""

import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from PIL import Image

from language import LanguageInterface, parse_numbers, tokenize
from neural_compute import render_request
from train_language import dataset


ROOT = Path(__file__).parent


class LanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.interface = LanguageInterface(ROOT / 'artifacts/language')

    def test_no_fading_images_appear_in_training(self):
        training, groups = dataset()
        self.assertFalse(any(media == 1 and fading for _, media, fading in training))
        self.assertEqual(len(groups['withheld_fading_images']), 96)

    def test_numbers_are_masked_while_parser_retains_them(self):
        first = 'generate a steady 110 hz tone for 1 seconds'
        second = 'generate a steady 997 hz tone for 3.5 seconds'
        self.assertEqual(tokenize(first), tokenize(second))
        parsed = parse_numbers(second, 0)
        self.assertEqual((parsed['frequency_hz'], parsed['duration_seconds']), (997, 3.5))

    def test_infers_composed_intent_and_defaults_from_words(self):
        for text, media, fading in [('generate a fading image', 'image', True),
                                    ('make a tone that gradually fades out', 'audio', True),
                                    ('generate a steady picture', 'image', False), ('tone', 'audio', False)]:
            intent = self.interface.interpret(text)
            self.assertEqual((intent['media'], intent['fading']), (media, fading))

    def test_rejects_unknown_tasks_and_negation(self):
        for text in ['write a story', 'make speech', 'generate a tone without fading', 'xyzzy blorp', '']:
            with self.assertRaises(ValueError):
                self.interface.interpret(text)

    def test_rejects_invalid_or_conflicting_numeric_parameters(self):
        for text, media in [('440 hz and 220 hz', 0), ('nan hz', 0), ('1e309 hz', 0),
                            ('-2 seconds', 0), ('22050 hz', 0), ('0 seconds', 0),
                            ('256.5 pixels', 1), ('5 watts', 0), ('440 hz', 1), ('8 cycles', 0),
                            ('decay 7', 1), ('16 cycles at 32 pixels', 1)]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_numbers(text, media)

    def test_language_to_audio_honors_frequency_duration_and_decay(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'artifacts') as temporary:
            manifest = render_request('generate a 660 hz tone that fades out for 0.5 seconds with decay 5',
                                      Path(temporary), language=ROOT / 'artifacts/language', primitives=ROOT / 'artifacts')
            with wave.open(manifest['output']) as audio:
                self.assertEqual((audio.getframerate(), audio.getnframes()), (44100, 22050))
                pcm = np.frombuffer(audio.readframes(audio.getnframes()), dtype='<i2').astype(np.float64)
            spectrum = np.abs(np.fft.rfft(pcm))
            peak = np.fft.rfftfreq(len(pcm), 1 / 44100)[np.argmax(spectrum[1:]) + 1]
            self.assertAlmostEqual(float(peak), 660, delta=2)
            self.assertLess(float(np.sqrt(np.mean(pcm[-4410:] ** 2))), float(np.sqrt(np.mean(pcm[:4410] ** 2))) / 10)

    def test_language_to_image_honors_size_and_fading(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'artifacts') as temporary:
            manifest = render_request('generate a fading image with 5 cycles at 128 pixels with decay 5',
                                      Path(temporary), language=ROOT / 'artifacts/language', primitives=ROOT / 'artifacts')
            image = np.array(Image.open(manifest['output']))
            self.assertEqual(image.shape, (128, 128))
            self.assertLess(float(np.std(image[-16:])), float(np.std(image[:16])) / 10)


if __name__ == '__main__':
    unittest.main()
