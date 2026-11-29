"""Render a demonstration-selected graph using saved weights only."""

import argparse
import json
from pathlib import Path

import numpy as np

from primitives import write_audio, write_image
from routing import Executor, Selector, select


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selector', type=Path, default=root / 'artifacts/routing/selector.safetensors')
    parser.add_argument('--request', type=Path, default=root / 'artifacts/routing/demonstrations.json')
    parser.add_argument('--primitives', type=Path, default=root / 'artifacts')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/routing-rendered')
    parser.add_argument('--frequency', type=float, default=440)
    parser.add_argument('--decay', type=float, default=5)
    parser.add_argument('--duration', type=float, default=2)
    args = parser.parse_args()
    if not 0 < args.frequency < 22050 or not 0 <= args.decay <= 6 or not np.isfinite(args.duration) or args.duration <= 0 or round(args.duration * 44100) < 1:
        parser.error('Require frequency in (0,22050), decay in [0,6], and a positive finite duration of at least one sample')
    request = json.loads(args.request.read_text())
    selector = Selector()
    selector.load_weights(str(args.selector))
    choices, confidence = select(selector, request['triples'])
    if np.any(choices == 3):
        parser.error('Selector rejected an operation demonstration; no media generated')
    executor = Executor(args.primitives)
    graph = request['graph']
    t = np.arange(round(args.duration * 44100)) / 44100
    phase = (args.frequency * t + 0.5) % 1 - 0.5
    coords = np.stack([2 * phase, 2 * args.decay * t / args.duration / 6 - 1], axis=-1)
    audio = executor.run(graph, coords, choices)
    axis = np.linspace(0, 8, 512)
    xx, yy = np.meshgrid(axis, axis)
    phase = (xx + yy + 0.5) % 1 - 0.5
    coords = np.stack([2 * phase, 2 * args.decay * yy / 8 / 6 - 1], axis=-1)
    pixels = executor.run(graph, coords, choices)
    args.output.mkdir(parents=True, exist_ok=True)
    write_audio(args.output / 'tone.wav', audio)
    write_image(args.output / 'pattern.png', pixels)
    metadata = {'learned_choices': choices.tolist(), 'confidence': confidence.tolist(),
                'frequency_hz': args.frequency, 'decay': args.decay, 'duration_seconds': args.duration,
                'note': 'Graph comes from request; only operation identities are inferred. Rendering adapters supply phase and envelope coordinates.'}
    (args.output / 'render.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(f'Wrote {args.output / "tone.wav"} and {args.output / "pattern.png"}')


if __name__ == '__main__':
    main()
