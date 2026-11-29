"""A small learned intent model plus an explicit bounded numeric parser.

This is a synthetic-language baseline, not a general language model. The neural
model predicts media/envelope categories; ordinary software parses numbers.
"""

import json
import re
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np


NUMBER = r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'


def tokenize(text):
    normalized = re.sub(NUMBER, ' <num> ', text.lower())
    return re.findall(r'<num>|[a-z]+', normalized)


def encode(texts, vocabulary):
    tokens = [tokenize(text)[:64] for text in texts]
    width = max(1, max((len(row) for row in tokens), default=0))
    encoded = np.zeros((len(texts), width), dtype=np.int32)
    for i, row in enumerate(tokens):
        encoded[i, :len(row)] = [vocabulary.get(word, 1) for word in row]
    return encoded


class IntentModel(nn.Module):
    def __init__(self, vocabulary_size):
        super().__init__()
        # Additive token evidence is a deliberate compositional prior. A shared
        # nonlinear encoder memorized the observed media/envelope combinations.
        self.token_logits = nn.Embedding(vocabulary_size, 5)
        # Convex additive classification needs no symmetry-breaking noise.
        # Zero initialization avoids arbitrary untrained token combinations.
        self.token_logits.weight = mx.zeros((vocabulary_size, 5))
        self.bias = mx.zeros(5)

    def __call__(self, tokens):
        # Unknown/padding words contribute no semantic features.
        mask = (tokens > 1)[..., None]
        logits = mx.sum(self.token_logits(tokens) * mask, axis=1) + self.bias
        return logits[:, :3], logits[:, 3:]


class LanguageInterface:
    def __init__(self, directory):
        directory = Path(directory)
        self.vocabulary = json.loads((directory / 'vocabulary.json').read_text())
        self.model = IntentModel(len(self.vocabulary) + 2)
        self.model.load_weights(str(directory / 'intent.safetensors'))
        mx.eval(self.model.parameters())

    def classify(self, texts):
        media, envelope = self.model(mx.array(encode(texts, self.vocabulary)))
        mx.eval(media, envelope)
        return np.array(mx.softmax(media, axis=-1)), np.array(mx.softmax(envelope, axis=-1))

    def interpret(self, text):
        tokens = tokenize(text)
        if not tokens or len(tokens) > 64:
            raise ValueError('Provide a positive tone or grayscale-pattern request of at most 64 tokens')
        if any(word in tokens for word in ['not', 'no', 'without', 'never']):
            raise ValueError('This bounded language prototype does not support negation')
        known = [word for word in tokens if word in self.vocabulary]
        if len(known) < len(tokens) / 2:
            raise ValueError('Too many words outside the trained request vocabulary')
        media_prob, envelope_prob = self.classify([text])
        media, envelope = int(np.argmax(media_prob[0])), int(np.argmax(envelope_prob[0]))
        if media == 2:
            raise ValueError('Request is outside the supported tone/grayscale-pattern tasks')
        confidence = min(float(media_prob[0, media]), float(envelope_prob[0, envelope]))
        if confidence < 0.8:
            raise ValueError('Intent is uncertain within the bounded request model')
        numbers = parse_numbers(text, media)
        if not envelope and numbers['decay_explicit']:
            raise ValueError('A decay parameter requires a fading-envelope request')
        return {'media': ['audio', 'image'][media], 'fading': bool(envelope),
                'confidence': confidence, 'media_probabilities': media_prob[0].tolist(),
                'envelope_probabilities': envelope_prob[0].tolist(), **numbers}


def parse_numbers(text, media):
    if re.search(r'\b(?:nan|inf(?:inity)?)\b', text, flags=re.IGNORECASE):
        raise ValueError('Numeric parameters must be finite')
    patterns = {
        'frequency_hz': rf'({NUMBER})\s*hz\b',
        'duration_seconds': rf'({NUMBER})\s*(?:seconds?|secs?|s)\b',
        'cycles': rf'({NUMBER})\s*cycles?\b',
        'size': rf'({NUMBER})\s*pixels?\b',
        'decay': rf'\bdecay\s+({NUMBER})',
    }
    defaults = {'frequency_hz': 440.0, 'duration_seconds': 2.0, 'cycles': 8.0, 'size': 256.0, 'decay': 5.0}
    spans, explicit = [], set()
    for key, pattern in patterns.items():
        matches = list(re.finditer(pattern, text, flags=re.IGNORECASE))
        if len(matches) > 1:
            raise ValueError(f'Only one {key} value is supported')
        if matches:
            defaults[key] = float(matches[0].group(1))
            spans.append(matches[0].span(1))
            explicit.add(key)
    if any(not any(start <= match.start() and match.end() <= end for start, end in spans) for match in re.finditer(NUMBER, text)):
        raise ValueError('Numeric values need supported units: Hz, seconds, cycles, pixels, or decay N')
    if not all(np.isfinite(value) for value in defaults.values()):
        raise ValueError('Numeric parameters must be finite')
    if media == 0 and explicit & {'cycles', 'size'}:
        raise ValueError('Cycles/pixels specify image output, not audio')
    if media == 1 and explicit & {'frequency_hz', 'duration_seconds'}:
        raise ValueError('Hz/seconds specify audio output, not a still image')
    if not 0 < defaults['frequency_hz'] < 22050 or not 1 / 44100 <= defaults['duration_seconds'] <= 10:
        raise ValueError('Audio requires frequency in (0,22050) Hz and duration from one sample to ten seconds')
    if defaults['size'] != int(defaults['size']) or not 32 <= defaults['size'] <= 1024:
        raise ValueError('Image size must be an integer from 32 to 1024 pixels')
    if not 0 < defaults['cycles'] < defaults['size'] / 2 or not 0 <= defaults['decay'] <= 6:
        raise ValueError('Cycles must be below spatial Nyquist; decay must be in [0,6]')
    defaults['size'] = int(defaults['size'])
    defaults['decay_explicit'] = 'decay' in explicit
    return defaults
