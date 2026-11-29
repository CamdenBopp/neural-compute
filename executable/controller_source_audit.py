"""Describe controller reuse without equating renderer linkage with learning."""
import argparse
import hashlib
import json
from pathlib import Path

from executable.experiment import save


def audit(root):
    root = Path(root); plan = json.loads((root/'plan.json').read_text())
    jobs = {job['id']:job for job in plan['jobs']}
    rows = []
    for name, job in jobs.items():
        if not name.startswith('new-visual-'):
            continue
        counterpart = name.replace('new-visual-', 'new-audio-', 1)
        if counterpart not in jobs:
            continue
        visual = root/'adapted'/name; audio = root/'adapted'/counterpart
        metrics = [p/'metrics.json' for p in [visual, audio]]
        if not all(p.exists() for p in metrics):
            continue
        paths = [p/'attempt-0/candidate.c' for p in [visual, audio]]
        hashes = [hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None for p in paths]
        rows.append({'visual_job':name, 'audio_job':counterpart,
                     'both_verified':all(json.loads(p.read_text())['success'] for p in metrics),
                     'candidate_source_present':all(p.exists() for p in paths),
                     'identical_controller_bytes':hashes[0] is not None and hashes[0]==hashes[1],
                     'candidate_sha256':hashes})
    result = {'complete':len(rows)==sum(n.startswith('new-visual-') for n in jobs),
              'paired_codebooks':len(rows), 'both_verified':sum(r['both_verified'] for r in rows),
              'identical_controller_bytes':sum(r['identical_controller_bytes'] for r in rows),
              'rows':rows,
              'scope':'Exact candidate bytes only, no normalization or semantic equivalence claim. Same source under two supplied renderers demonstrates executable portability. Neural transfer claims additionally require paired base/control performance, held-out evaluation and training provenance.'}
    save(root/'controller-source-comparison.json', result)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'}), flush=True)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True)
    audit(parser.parse_args().root)
