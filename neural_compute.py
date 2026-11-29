"""Render bounded language requests using learned intent and numerical operators."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from language import LanguageInterface
from primitives import compose, load_model, oscillate, write_audio, write_image


def render_request(text, output, *, language, primitives, profile='mlp'):
    interface = LanguageInterface(language)
    intent = interface.interpret(text)
    if profile == 'structured':
        from precision import StructuredExecutor
        executor = StructuredExecutor(primitives)
        sine, decay, multiply = executor.sine, executor.decay, executor.multiply
    elif profile == 'mlp':
        sine = load_model(primitives / 'compute.safetensors')
        decay = load_model(primitives / 'decay.safetensors')
        multiply = load_model(primitives / 'multiply.safetensors', 2)
    else:
        raise ValueError('Unknown operator profile')
    if intent['media'] == 'audio':
        t = np.arange(round(intent['duration_seconds'] * 44100)) / 44100
        phase, elapsed = t * intent['frequency_hz'], t / intent['duration_seconds']
        values = compose(sine, decay, multiply, phase, elapsed, intent['decay']) if intent['fading'] else oscillate(sine, phase)
        artifact = output / 'output.wav'
        output.mkdir(parents=True, exist_ok=True)
        write_audio(artifact, values)
    else:
        axis = np.linspace(0, 1, intent['size'])
        xx, yy = np.meshgrid(axis, axis)
        phase = intent['cycles'] * (xx + yy)
        values = compose(sine, decay, multiply, phase, yy, intent['decay']) if intent['fading'] else oscillate(sine, phase)
        artifact = output / 'output.png'
        output.mkdir(parents=True, exist_ok=True)
        write_image(artifact, values)
    manifest = {'request': text, 'intent': intent, 'output': str(artifact), 'operator_profile': profile,
                'weights_sha256': {name: hashlib.sha256((primitives / f'{name}.safetensors').read_bytes()).hexdigest() for name in ['compute', 'multiply', 'decay']},
                'language_weights_sha256': hashlib.sha256((language / 'intent.safetensors').read_bytes()).hexdigest(),
                'limits': 'Learned media/envelope intent; software numeric parsing and a fixed graph decoder; learned numerical operators. This is a bounded prototype, not unrestricted text-to-media generation.'}
    (output / 'request.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', help='For example: generate a 440 Hz tone that gradually fades out')
    parser.add_argument('--language', type=Path, default=root / 'artifacts/language')
    parser.add_argument('--primitives', type=Path, default=root / 'artifacts')
    parser.add_argument('--profile', choices=['mlp', 'structured'], default='mlp')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/request')
    args = parser.parse_args()
    try:
        manifest = render_request(args.request, args.output, language=args.language, primitives=args.primitives, profile=args.profile)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
