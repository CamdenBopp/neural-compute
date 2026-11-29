"""Learned periodic vowel-like waveforms built on the shared sine primitive.

This is a five-token periodic resynthesizer, not text-to-speech. Stock macOS
speech supplies training labels; no speech service is used during inference.
"""

import argparse
import json
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np

from operator_library import PrimitiveLibrary
from primitives import load_model, oscillate, write_audio


TOKENS = ['ah', 'eh', 'ee', 'oh', 'oo']
HARMONICS = 64


def harmonic_features(sine, phase):
    phase = np.asarray(phase, dtype=np.float64)[..., None] * np.arange(1, HARMONICS + 1)
    return np.concatenate([oscillate(sine, phase), oscillate(sine, phase + 0.25)], axis=-1)


def make_voice():
    return nn.Linear(HARMONICS * 2, len(TOKENS), bias=False)


def predict_waveforms(sine, voice, phase, batch_size=2048):
    phase = np.asarray(phase, dtype=np.float64)
    flat = phase.ravel()
    pieces = []
    for start in range(0, len(flat), batch_size):
        features = harmonic_features(sine, flat[start:start + batch_size])
        output = voice(mx.array(features, dtype=mx.float32))
        mx.eval(output)
        pieces.append(np.array(output))
    return np.concatenate(pieces).reshape(*phase.shape, len(TOKENS))


def render_tokens(tokens, output, *, directory, primitives, library, pitch=180, duration=0.3):
    if not tokens or len(tokens) > 32 or any(token not in TOKENS for token in tokens):
        raise ValueError('Provide up to 32 tokens chosen from ah, eh, ee, oh, oo')
    if not np.isfinite(pitch) or not 80 <= pitch <= 300 or not np.isfinite(duration) or not 0.1 <= duration <= 1:
        raise ValueError('Pitch must be 80..300 Hz and token duration 0.1..1 seconds')
    sine = load_model(primitives / 'compute.safetensors')
    voice = make_voice()
    voice.load_weights(str(directory / 'vowel-head.safetensors'))
    operators = PrimitiveLibrary(library, primitives)
    sample_rate = 44100
    t = np.arange(round(duration * sample_rate)) / sample_rate
    # Up to 300 * 64 = 19.2 kHz, below this renderer's 22.05 kHz Nyquist.
    waveforms = predict_waveforms(sine, voice, t * pitch)
    ramp = np.clip(np.minimum(t / 0.02, (duration - t) / 0.02), 0, 1)
    envelope = np.clip(operators.interpolate(0, 1, ramp), 0, 1)
    pieces = []
    for token in tokens:
        signal = np.clip(waveforms[:, TOKENS.index(token)], -1, 1)
        pieces.append(operators.multiply(signal, envelope))
        pieces.append(np.zeros(round(0.05 * sample_rate), dtype=np.float32))
    audio = np.concatenate(pieces[:-1])
    output.mkdir(parents=True, exist_ok=True)
    write_audio(output / 'vowels.wav', audio, sample_rate)
    manifest = {'tokens': tokens, 'pitch_hz': pitch, 'token_duration_seconds': duration,
                'sample_rate': sample_rate, 'samples': len(audio), 'harmonics': HARMONICS,
                'limits': 'Five periodic waveforms learned from extracted stock-voice cycles. Text tokenization, timing, phase coordinates and gaps are supplied by software. Neural sine features, a learned linear voice head, learned interpolation and learned multiplication generate samples. Changing pitch scales spectral formants too; this is not natural formant-preserving speech, word synthesis or an intelligibility result.'}
    (output / 'speech-render.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tokens', nargs='?', default='ah eh ee oh oo')
    parser.add_argument('--directory', type=Path, default=root / 'artifacts/vowels')
    parser.add_argument('--primitives', type=Path, default=root / 'artifacts')
    parser.add_argument('--library', type=Path, default=root / 'artifacts/library')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/vowel-render')
    parser.add_argument('--pitch', type=float, default=180)
    parser.add_argument('--duration', type=float, default=0.3)
    args = parser.parse_args()
    try:
        result = render_tokens(args.tokens.lower().split(), args.output, directory=args.directory,
                               primitives=args.primitives, library=args.library, pitch=args.pitch, duration=args.duration)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
