"""Explicit interrupted-generation recovery, then unchanged registered work."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
REG = json.loads((ROOT / 'registration.json').read_text())

def save(name, data):
    (ROOT / name).write_text(json.dumps(data, indent=2) + '\n')

def run(name, args):
    save('status.json', {'state': 'running', 'job': name, 'utc': datetime.now(timezone.utc).isoformat()})
    with (ROOT / (name + '.log')).open('xb') as log:
        subprocess.run([sys.executable, '-B', *args], stdout=log, stderr=subprocess.STDOUT, check=True)

try:
    for job in REG['scientific_jobs']:
        assert hashlib.sha256((Path(job['cohort']) / 'plan.json').read_bytes()).hexdigest() == job['plan_sha256']
    actor = Path(REG['recovery_actor'])
    run('interrupted-retention-recovery', ['-m', 'executable.retention', 'adapted', '--root', str(actor), '--resume', '--resume-reason', REG['reason']])
    for path, checksum in REG['completed_metrics'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == checksum
    generated = json.loads((Path(REG['partial_target']) / 'attempt-0/generation.json').read_text())
    old = REG['partial_token_ids']
    matches = generated['generated_token_ids'][:len(old)] == old
    save('recovery-audit.json', {'completed_metrics_unchanged': len(REG['completed_metrics']), 'interrupted_tokens': len(old), 'restarted_generation_tokens': generated['generated_tokens'], 'recorded_prefix_matches': matches, 'scope': 'One incomplete, unevaluated action restarted at the same seed; archived original retained. Interrupted physical tokens are additional compute, not an accepted candidate or independent sample. Prefix equality is audited, not assumed.'})
    if not matches:
        raise RuntimeError('Regenerated token prefix differs; inspect without selecting another candidate')
    run('remaining-retention', ['-m', 'executable.request_retention', 'run', '--root', 'artifacts/executable/request-diversity/retention-1'])
    run('retention-aggregate', ['-m', 'executable.request_results', 'retention', '--root', 'artifacts/executable/request-diversity/retention-1'])
    run('morse-feedback-control', ['-m', 'executable.morse_feedback_control', 'run', '--root', 'artifacts/executable/request-diversity/morse-feedback-control-1'])
    retention = json.loads(Path('artifacts/executable/request-diversity/retention-1/aggregate.json').read_text())
    morse = json.loads(Path('artifacts/executable/request-diversity/morse-feedback-control-1/comparison.json').read_text())
    save('completion-results.json', {'retention': retention, 'morse': morse, 'scope': 'Complete registered cohorts; historical baselines reused once. No extra model sampling or training in aggregation.'})
    save('status.json', {'state': 'complete'})
except Exception as error:
    save('status.json', {'state': 'stopped_for_inspection', 'error': str(error), 'scope': 'No automatic retry or candidate selection.'})
    raise
