"""Measure benefit of choosing which bends pass at the observed acceptance rate."""
import argparse
import json
from collections import defaultdict

import numpy as np

from .bend_listening_windows import ROOT,MODES


def run(out):
    key=lambda r:(r['source'],r['seed'],r['kind'],r['layout'])
    ref=ROOT/'curved-repair-audit-7pm9ljrg'
    raw_dir=json.loads((ref/'summary.json').read_text())['archive']
    raw={key(r):r for r in json.loads((ROOT/raw_dir/'results.json').read_text())}
    rows=json.loads((out/'results.json').read_text())
    report={}
    for cohort in ('environmental','shifted'):
        group=[r for r in rows if r['cohort']==cohort and r['kind']=='curved' and r['action']>=3]
        table={}
        for m in MODES:
            strata=defaultdict(list)
            for r in group:
                delta=raw[key(r)]['raw'][r['owner']][r['action']-1][0]
                strata[r['action']].append((delta,r['arms'][m]['selected_gate']))
            totals=np.array([pair for pairs in strata.values() for pair in pairs])
            gain,passed=totals.T
            expected=sum(np.mean([p for _,p in pairs])*sum(d for d,_ in pairs) for pairs in strata.values())
            table[m]=dict(bends=len(group),accepted=int(passed.sum()),beneficial=int(((gain>0)&(passed>0)).sum()),
                          harmful=int(((gain<0)&(passed>0)).sum()),gain=int(gain@passed),always_gain=int(gain.sum()),
                          randomized_expected_gain=float(expected))
        report[cohort]=table
    (out/'acceptance-audit.json').write_text(json.dumps(report,indent=2))
    print(report)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory')
    run(ROOT/parser.parse_args().directory)
