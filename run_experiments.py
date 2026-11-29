"""Reproduce every bounded experiment and retain per-stage logs and failures."""

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).parent
ARTIFACTS = ROOT / 'artifacts'


def source_hashes():
    files = [*ROOT.glob('*.py'), ROOT / 'requirements.txt']
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(files)}


def folder(name, seed):
    return ARTIFACTS / (name if seed == 42 else f'{name}-seed-{seed}')


def stages_for(seed, reuse):
    base = ARTIFACTS if seed == 42 else ARTIFACTS / f'seed-{seed}'
    recurrent = folder('recurrent', seed)
    linear = folder('recurrent-linear', seed)
    library = folder('library', seed)
    language = folder('language', seed)
    composer = folder('composer', seed)
    vowels = folder('vowels', seed)
    stages = []

    def add(name, script, arguments=(), dependencies=(), weights=()):
        args = [str(a) for a in arguments]
        if reuse and weights and all(Path(path).is_file() for path in weights):
            args.append('--load')
        stages.append({'id': f'{seed}/{name}', 'command': [sys.executable, str(ROOT / script), *args],
                       'dependencies': [f'{seed}/{d}' for d in dependencies]})

    sine_args = ['--seed', seed, '--output', base]
    if reuse and (base / 'compute.safetensors').is_file():
        sine_args = ['--seed', seed, '--checkpoint', base / 'compute.safetensors', '--output', base / 'verification/sine']
    add('sine', 'experiment.py', sine_args)
    add('composition', 'composition.py', ['--seed', seed, '--output', base], ['sine'],
        [base / 'multiply.safetensors', base / 'decay.safetensors'])
    for architecture, directory in [('gru', recurrent), ('linear', linear)]:
        add(f'recurrent-{architecture}', 'recurrent.py', ['--seed', seed, '--architecture', architecture, '--output', directory],
            weights=[directory / 'accumulator.safetensors'])
    add('library', 'train_library.py', ['--seed', seed, '--base', base, '--integrator', linear, '--output', library],
        ['composition', 'recurrent-linear'], [library / f'{name}.safetensors' for name in ['addition', 'interpolation', 'convolution', 'normal_quantile']])
    add('routing', 'learn_routing.py', ['--seed', seed, '--primitives', base, '--output', folder('routing', seed)],
        ['composition'], [folder('routing', seed) / 'selector.safetensors'])
    add('composer', 'learn_composer.py', ['--seed', seed, '--primitives', base, '--output', composer],
        ['composition'], [composer / 'composer.safetensors'])
    add('latent', 'evaluate_latent.py', ['--seed', seed, '--primitives', base, '--composer', composer / 'composer.safetensors',
                                      '--output', folder('latent', seed)], ['composer'])
    add('language', 'train_language.py', ['--seed', seed, '--output', language],
        weights=[language / 'intent.safetensors', language / 'vocabulary.json'])
    add('vowels', 'train_vowels.py', ['--seed', seed, '--primitives', base, '--output', vowels],
        ['sine'], [vowels / 'vowel-head.safetensors'])
    add('vowel-render', 'vowel_synthesis.py', ['--primitives', base, '--directory', vowels, '--library', library,
                                            '--output', folder('vowel-render', seed)], ['vowels', 'library'])
    add('language-audio', 'neural_compute.py', ['generate a 440 hz tone that gradually fades out for 2 seconds',
                                            '--language', language, '--primitives', base, '--output', folder('language-tone', seed)],
        ['language', 'composition'])
    add('language-image', 'neural_compute.py', ['generate a fading image with 8 cycles at 256 pixels with decay 5',
                                            '--language', language, '--primitives', base, '--output', folder('language-image', seed)],
        ['language', 'composition'])
    add('video', 'render_video.py', ['--checkpoint', base / 'compute.safetensors',
                                   '--output', folder('video', seed) / 'moving-pattern.mp4'], ['sine'])
    add('machine-ablation', 'machine_ablation.py', ['--seed', seed, '--output', folder('machine-ablation', seed)],
        weights=[folder('machine-ablation', seed) / f'{variant}.safetensors' for variant in ['io-only', 'code-only', 'code-and-io']])
    add('trace-ablation', 'trace_ablation.py', ['--seed', seed, '--output', folder('trace-ablation', seed)],
        weights=[folder('trace-ablation', seed) / f'{variant}.safetensors' for variant in ['output-only', 'trace-supervised', 'shuffled-traces']])
    precision = folder('precision', seed)
    add('precision', 'train_precision.py', ['--seed', seed, '--output', precision],
        weights=[precision / 'profile.json', *[precision / f'{name}.safetensors' for name in ['compute', 'decay', 'multiply', 'addition', 'interpolation', 'convolution', 'normal_quantile', 'integrator']]])
    routing_directory = folder('routing', seed)
    routing_report = routing_directory / ('routing-metrics-reloaded.json' if reuse and (routing_directory / 'selector.safetensors').is_file() else 'routing-metrics.json')
    add('precision-comparison', 'evaluate_precision.py', ['--seed', seed, '--profile', precision, '--baseline', base,
                                                       '--baseline-library', library, '--routing-report', routing_report,
                                                       '--output', folder('precision-comparison', seed)], ['precision', 'library', 'routing'])
    add('latent-precision', 'evaluate_latent.py', ['--seed', seed, '--profile', 'structured', '--primitives', precision,
                                                '--composer', composer / 'composer.safetensors', '--output', folder('latent-precision', seed)],
        ['precision', 'composer'])
    add('precision-audio', 'neural_compute.py', ['generate a 440 hz tone that gradually fades out for 2 seconds',
                                              '--profile', 'structured', '--language', language, '--primitives', precision,
                                              '--output', folder('precision-request', seed)], ['precision', 'language'])
    add('precision-video', 'render_video.py', ['--profile', 'structured', '--checkpoint', precision / 'compute.safetensors',
                                             '--output', folder('precision-video', seed) / 'moving-pattern.mp4'], ['precision'])
    add('controller', 'train_controller.py', ['--seed', seed, '--profile', precision, '--composer', composer / 'composer.safetensors',
                                            '--output', folder('controller', seed)], ['precision', 'composer'],
        [folder('controller', seed) / 'controller.json', folder('controller', seed) / 'controller.safetensors'])
    if seed == 42:
        add('controller-no-residuals', 'train_controller.py', ['--seed', seed, '--profile', precision,
                                                            '--composer', composer / 'composer.safetensors', '--no-residual-features',
                                                            '--output', ARTIFACTS / 'controller-no-residuals'], ['precision', 'composer'],
            [ARTIFACTS / 'controller-no-residuals/controller.json', ARTIFACTS / 'controller-no-residuals/controller.safetensors'])
    for stage in stages:
        if stage['id'].endswith(('/machine-ablation', '/trace-ablation')):
            stage['dependencies'].append('corpus')
    return stages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds', default='42', help='Comma-separated seeds, e.g. 42,43,44')
    parser.add_argument('--reuse', action='store_true', help='Reevaluate compatible saved weights instead of retraining')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        seeds = [int(s) for s in args.seeds.split(',')]
    except ValueError:
        parser.error('--seeds must be comma-separated integers')
    if not seeds or len(seeds) != len(set(seeds)) or any(seed < 0 for seed in seeds):
        parser.error('Provide distinct nonnegative seeds')
    if 42 not in seeds:
        parser.error('Include seed 42 to generate the baseline fixtures required by the full regression suite; individual experiment scripts support other seeds directly')
    plan = [{'id': 'corpus', 'command': [sys.executable, str(ROOT / 'build_machine_corpus.py')], 'dependencies': []}]
    for seed in seeds:
        plan.extend(stages_for(seed, args.reuse))
    plan.append({'id': 'tests', 'command': [sys.executable, '-m', 'unittest', 'discover', '-v'],
                 'dependencies': [f'42/{name}' for name in ['composition', 'routing', 'library', 'language', 'recurrent-gru', 'recurrent-linear', 'vowels', 'precision', 'controller']] if 42 in seeds else []})
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return
    run_directory = ARTIFACTS / 'runs' / str(time.time_ns())
    run_directory.mkdir(parents=True, exist_ok=True)
    initial_sources = source_hashes()
    results = {}
    start = time.perf_counter()
    for stage in plan:
        failed = [dependency for dependency in stage['dependencies'] if results[dependency]['status'] != 'passed']
        if failed:
            results[stage['id']] = {**stage, 'status': 'skipped_failed_dependency', 'failed_dependencies': failed}
            (run_directory / 'stages.json').write_text(json.dumps(results, indent=2) + '\n')
            print(f'{stage["id"]}: skipped after failed dependencies {failed}', flush=True)
            continue
        log = run_directory / (stage['id'].replace('/', '-') + '.log')
        stage_start = time.perf_counter()
        print(f'{stage["id"]}: running', flush=True)
        with log.open('w') as stream:
            process = subprocess.run(stage['command'], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        result = {**stage, 'status': 'passed' if process.returncode == 0 else 'failed',
                  'returncode': process.returncode, 'seconds': time.perf_counter() - stage_start, 'log': str(log)}
        results[stage['id']] = result
        # Persist after every completed stage so interruption retains exact state.
        (run_directory / 'stages.json').write_text(json.dumps(results, indent=2) + '\n')
        print(f'{stage["id"]}: {result["status"]} ({result["seconds"]:.1f}s)', flush=True)
    stages_passed = all(result['status'] == 'passed' for result in results.values())
    sources_unchanged = initial_sources == source_hashes()
    summary = {'seeds': seeds, 'reuse': args.reuse, 'seconds': time.perf_counter() - start,
               'all_operational_stages_passed': stages_passed, 'source_consistency_passed': sources_unchanged,
               'source_sha256': initial_sources, 'python': platform.python_version(), 'platform': platform.platform(),
               'results': results,
               'limits': 'Operational success includes research experiments with negative scientific results. It does not imply machine-code benefit, feed-forward compositional generalization, arbitrary-language support or natural connected speech.'}
    (run_directory / 'run.json').write_text(json.dumps(summary, indent=2) + '\n')
    (ARTIFACTS / 'latest-run.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f'Report: {run_directory / "run.json"}', flush=True)
    if not stages_passed or not sources_unchanged:
        raise SystemExit('A stage failed/skipped or runtime source changed during this run; inspect the saved report')


if __name__ == '__main__':
    main()
