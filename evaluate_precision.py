"""Compare arithmetic profiles on identical supplied graphs and media requests."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from experiment import environment
from learn_routing import oracle_graph
from operator_library import PrimitiveLibrary
from precision import StructuredExecutor, StructuredLibrary
from primitives import compose, errors, oscillate, write_audio, write_image
from routing import Executor
from train_library import bilinear_oracle


def summarize(cases):
    result = {}
    for family in sorted({c['family'] for c in cases}):
        group = [c for c in cases if c['family'] == family]
        result[family] = {'graphs': len(group)}
        for method in ['mlp', 'structured']:
            result[family][method] = {
                'mean_rmse': float(np.mean([c[method]['rmse'] for c in group])),
                'worst_rmse': max(c[method]['rmse'] for c in group),
                'worst_absolute_error': max(c[method]['max_absolute_error'] for c in group),
                'graphs_meeting_numerical_target': sum(c[method]['rmse'] < 0.01 and c[method]['max_absolute_error'] < 0.05 for c in group),
            }
    return result


def tone_spur_db(audio, sample_rate=44100, frequency=440):
    spectrum = np.abs(np.fft.rfft(audio))
    carrier = round(frequency * len(audio) / sample_rate)
    amplitude = spectrum[carrier]
    spectrum[max(0, carrier - 1):carrier + 2] = 0
    return float(20 * np.log10(max(np.max(spectrum), 1e-30) / amplitude))


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--profile', type=Path, default=root / 'artifacts/precision')
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--baseline-library', type=Path)
    parser.add_argument('--routing-report', type=Path)
    parser.add_argument('--output', type=Path, default=root / 'artifacts/precision-comparison')
    args = parser.parse_args()
    suffix = '' if args.seed == 42 else f'-seed-{args.seed}'
    baseline = args.baseline or (root / 'artifacts' if args.seed == 42 else root / f'artifacts/seed-{args.seed}')
    baseline_library_path = args.baseline_library or root / f'artifacts/library{suffix}'
    routing_path = args.routing_report or root / f'artifacts/routing{suffix}/routing-metrics.json'
    routing = json.loads(routing_path.read_text())
    mapping = np.array(routing['bank_oracle_mapping'])
    old = Executor(baseline)
    precise = StructuredExecutor(args.profile)
    old_library = PrimitiveLibrary(baseline_library_path, baseline, root / f'artifacts/recurrent-linear{suffix}')
    library = StructuredLibrary(args.profile)
    args.output.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed + 20000)
    coordinates = rng.uniform(-1, 1, (4096, 2)).astype(np.float32)
    cases = []
    for source in routing['cases']:
        graph = source['graph']
        # Match each network's actual float32 input, then use float64 references.
        expected = oracle_graph(graph, coordinates.astype(np.float64), mapping)
        old_values = old.run(graph, coordinates, mapping)
        precise_values = precise.run(graph, coordinates, mapping)
        cases.append({'family': source['family'], 'graph': graph,
                      'mlp': errors(expected, old_values), 'structured': errors(expected, precise_values)})
    families = summarize(cases)
    image_path = baseline / 'pattern.png'
    image = np.array(Image.open(image_path).convert('L'), dtype=np.float32) / 127.5 - 1
    xx, yy = np.meshgrid(np.linspace(-1, 1, 256), np.linspace(-1, 1, 256))
    angle = np.pi / 6
    exact_x, exact_y = xx * np.cos(angle) - yy * np.sin(angle), xx * np.sin(angle) + yy * np.cos(angle)
    reference_image = bilinear_oracle(image, exact_x, exact_y)
    image_metrics = {}
    for name, operators in [('mlp', old_library), ('structured', library)]:
        x, y = operators.rotate(xx, yy, 1 / 12)
        values = operators.sample_image(image, x, y)
        write_image(args.output / f'{name}-rotated.png', values)
        image_metrics[name] = errors(reference_image, values)
    write_image(args.output / 'reference-rotated.png', reference_image)
    sample_rate = 44100
    t = np.arange(2 * sample_rate) / sample_rate
    expected_audio = np.sin(2 * np.pi * 440 * t) * np.exp(-5 * t / 2)
    audio_metrics = {}
    for name, executor in [('mlp', old), ('structured', precise)]:
        audio = compose(executor.sine, executor.decay, executor.multiply, t * 440, t / 2, 5)
        write_audio(args.output / f'{name}-fading-tone.wav', audio)
        tone = oscillate(executor.sine, t * 440)
        audio_metrics[name] = {**errors(expected_audio, audio), 'steady_tone_worst_spur_dbc': tone_spur_db(tone)}
    integration = []
    for length in [256, 1024, 4096]:
        for distribution in ['zero_mean', 'positive']:
            increments = rng.uniform(-0.05 if distribution == 'zero_mean' else 0, 0.05, length).astype(np.float32)
            reference = np.cumsum(increments.astype(np.float64))
            integration.append({'length': length, 'distribution': distribution,
                                'max_reference_magnitude': float(np.max(np.abs(reference))),
                                'mlp_trained_linear_cell': errors(reference, old_library.integrate(increments)),
                                'least_squares_linear_cell': errors(reference, library.integrate(increments))})
    graphs_pass = all(c['structured']['rmse'] < 0.01 and c['structured']['max_absolute_error'] < 0.05 for c in cases)
    media_pass = image_metrics['structured']['rmse'] < 0.001 and image_metrics['structured']['max_absolute_error'] < 0.01 and audio_metrics['structured']['rmse'] < 1e-5
    report = {
        'experiment': 'paired_execution_precision_comparison', 'environment': environment(), 'seed': args.seed,
        'routing_report_sha256': hashlib.sha256(routing_path.read_bytes()).hexdigest(),
        'source_image_sha256': hashlib.sha256(image_path.read_bytes()).hexdigest(),
        'profile_sha256': hashlib.sha256((args.profile / 'profile.json').read_bytes()).hexdigest(),
        'graph_inputs': len(coordinates), 'graph_count': len(cases), 'families': families, 'cases': cases,
        'image_rotation': image_metrics, 'audio': audio_metrics, 'integration_extrapolation': integration,
        'all_structured_graphs_meet_original_numerical_target': bool(graphs_pass),
        'structured_media_precision_gates_passed': bool(media_pass),
        'limits': 'Both profiles evaluate identical caller-supplied graphs with correct explicit routing, the same float32 inputs and float64 analytic references. This isolates execution error, not learned planning. The profiles differ in architecture, fitted parameter count, fitting method and training-example budget. Long integration states exceed training ranges and are extrapolation evidence only. Float32 rounding remains; no formal global accuracy guarantee is claimed.',
    }
    (args.output / 'comparison-metrics.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: value for key, value in report.items() if key not in ['cases', 'integration_extrapolation']}, indent=2))
    if not graphs_pass or not media_pass:
        raise SystemExit('Structured graph/media precision gate failed')


if __name__ == '__main__':
    main()
