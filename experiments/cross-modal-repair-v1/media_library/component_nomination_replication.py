"""Replication of nomination rules on disjoint environmental backgrounds."""
from concurrent.futures import ProcessPoolExecutor
import json
import tempfile
from pathlib import Path

from . import local_track_nominations as local


def chunk(job):
    local.study.SEEDS = (64013, 64014)
    return local.study.evaluate_file(job)


def run():
    root = local.prior.ROOT
    out = Path(tempfile.mkdtemp(prefix='component-replication-', dir=root))
    cohort = 'floor-holdout-hghul_du'
    plan = dict(cohort=cohort,seeds=[64013,64014],
                primary='Per-component minus global nomination at 10 Hz, paired shortlist ceiling and guarded selected count. Preserve the local and protected rules as secondary controls.',
                scope='Two new mixture seeds on 30 previously used environmental sources disjoint from the 27-source exploratory study; rotate same frozen fitter checkpoints by layout.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    files = json.loads((root/cohort/'manifest.json').read_text())
    original = json.loads((root/'repair-category-shift-e3un_esn/manifest.json').read_text())
    assert {r['src_file'] for r in files}.isdisjoint(r['src_file'] for r in original)
    with ProcessPoolExecutor(max_workers=4) as workers:
        rows = [row for group in workers.map(chunk,enumerate(files)) for row in group]
    assert len(rows)==180
    (out/'results.json').write_text(json.dumps(rows))
    local.run(out.name,cohort)


if __name__=='__main__':
    run()
