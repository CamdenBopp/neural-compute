"""Immutable phase-two runs and legacy-baseline integrity checks."""

import datetime
import hashlib
import json
import platform
import resource
import tarfile
import time
from pathlib import Path

import mlx.core as mx


ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts/phase2'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def baseline_manifest():
    pointer = json.loads((ROOT / 'baseline_archives/latest.json').read_text())
    return Path(pointer['manifest'])


def verify_baselines():
    path = baseline_manifest()
    manifest = json.loads(path.read_text())
    mismatches = [name for name, value in manifest['files'].items() if not (ROOT / name).is_file() or digest(ROOT / name) != value['sha256']]
    if mismatches:
        raise RuntimeError(f'Legacy baseline files changed: {mismatches[:10]}')
    return {'manifest': str(path), 'manifest_sha256': digest(path), 'verified_files': len(manifest['files'])}


def source_hashes():
    return {str(path.relative_to(ROOT)): digest(path) for path in sorted((ROOT / 'phase2').rglob('*')) if path.is_file() and path.suffix in ['.py', '.json']}


def new_run(experiment, configuration):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    directory = ARTIFACTS / experiment / stamp
    directory.mkdir(parents=True, exist_ok=False)
    start = {'experiment': experiment, 'created_utc': stamp, 'configuration': configuration,
             'source_sha256': source_hashes(), 'legacy_baselines': verify_baselines(),
             'python': platform.python_version(), 'platform': platform.platform()}
    archive = directory / 'source.tar.gz'
    with tarfile.open(archive, 'w:gz') as tar:
        for name in start['source_sha256']:
            tar.add(ROOT / name, arcname=name)
        if (ROOT / 'phase2/README.md').is_file():
            tar.add(ROOT / 'phase2/README.md', arcname='phase2/README.md')
    start['source_archive_sha256'] = digest(archive)
    (directory / 'configuration.json').write_text(json.dumps(start, indent=2) + '\n')
    return directory, start


def finish_run(directory, start, report):
    report.update({'provenance': start, 'runtime_source_unchanged': source_hashes() == start['source_sha256'],
                   'legacy_baselines_after_run': verify_baselines()})
    path = directory / 'metrics.json'
    path.write_text(json.dumps(report, indent=2) + '\n')
    if not report['runtime_source_unchanged']:
        raise RuntimeError('Phase-two runtime source changed while the experiment was running')
    return path


def memory_report():
    return {'mlx_peak_bytes': int(mx.get_peak_memory()),
            'process_peak_rss_bytes': int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)}


def timed_inference(model, coordinates, operations, repeats=50):
    for _ in range(5):
        mx.eval(model(coordinates, operations))
    start = time.perf_counter()
    for _ in range(repeats):
        mx.eval(model(coordinates, operations))
    return (time.perf_counter() - start) / repeats
