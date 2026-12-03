"""Check frozen phase evaluation on a third disjoint recording cohort."""
from concurrent.futures import ProcessPoolExecutor
import json
import tempfile
from pathlib import Path

from . import phase_track_verifier as phase


def chunk(job):
    phase.study.SEEDS = (819201,819202)
    return phase.study.evaluate_file(job)


def run():
    cohort = 'nomination-holdout-eeq6qh14'
    out = Path(tempfile.mkdtemp(prefix='phase-third-cohort-',dir=phase.ROOT))
    plan = dict(primary='Guarded phase vs guarded magnitude on per-component shortlist, selected 10 Hz, compare with incumbent. 25 Hz secondary.',
                seeds=[819201,819202],cohort=cohort,rules='Frozen from phase-track-verifier-7zmqr19f, 1024 PCM samples.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    files = json.loads((phase.ROOT/cohort/'manifest.json').read_text())
    for prior in ('floor-holdout-hghul_du','repair-category-shift-e3un_esn'):
        history = json.loads((phase.ROOT/prior/'manifest.json').read_text())
        assert {r['src_file'] for r in files}.isdisjoint(r['src_file'] for r in history)
    with ProcessPoolExecutor(max_workers=4) as workers:
        rows = [r for group in workers.map(chunk,enumerate(files)) for r in group]
    assert len(rows)==108
    (out/'results.json').write_text(json.dumps(rows))
    nominations = phase.local.run(out.name,cohort)
    phase.run({'third':(nominations.name,out.name,cohort)})


if __name__=='__main__':
    run()
