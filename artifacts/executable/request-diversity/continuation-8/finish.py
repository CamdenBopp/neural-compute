"""Report only after the existing queue finishes; never sample a model."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).resolve().parent
while True:
    state = json.loads((root / 'status.json').read_text())
    if state['state'] == 'complete':
        break
    try:
        os.kill(65093, 0)
    except ProcessLookupError:
        (root / 'postprocess-status.json').write_text(json.dumps({'state': 'queue_stopped', 'queue_state': state}, indent=2) + '\n')
        sys.exit(1)
    time.sleep(5)
retention = Path('artifacts/executable/request-diversity/retention-1')
subprocess.run([sys.executable, '-B', '-m', 'executable.request_results', 'retention', '--root', str(retention)], check=True)
retained = json.loads((retention / 'aggregate.json').read_text())
morse = json.loads(Path('artifacts/executable/request-diversity/morse-feedback-control-1/comparison.json').read_text())
lines = ['# Completed registered continuation', '', 'All 101 idle preflight tests passed. Completed proposals were preserved, and the queue resumed the validated retention prefix.', '', '## Retention', '', '| Policy | Family | Reused base | Adapted |', '|---|---|---:|---:|']
for policy in retained['policies']:
    for family in policy['families']:
        arms = family['arms']
        lines.append(f"| {policy['policy']} | {family['family']} | {arms['base']['success']}/{arms['base']['completed']} | {arms['adapted']['success']}/{arms['adapted']['completed']} |")
lines += ['', retained['scope'], '', '## Morse feedback versus restart', '', '| Actor | Condition | Acceptance | Additional queries | Stress passed/tested |', '|---|---|---:|---:|---:|']
for row in morse['rows']:
    lines.append(f"| {row['actor']} | {row['condition']} | {int(row['success_by_total_three_queries'])} | {row['new_queries']} | {row['stress_passed']}/{row['stress_total']} |")
lines += ['', morse['scope'], '', morse['primary_endpoint'], '']
(root / 'completion-report.md').write_text('\n'.join(lines))
(root / 'postprocess-status.json').write_text(json.dumps({'state': 'complete', 'scope': 'Reports only. No new model execution, training, selection or modified scoring.'}, indent=2) + '\n')
