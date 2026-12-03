"""Condition the random-owner control on the action preferred by the learned router."""
import argparse
import json

import numpy as np

from .one_check_localization import ROOT


def run(out):
    summary=json.loads((out/'summary.json').read_text())
    rows=json.loads((ROOT/summary['archive']/'results.json').read_text())
    with np.load(out/'weights.npz') as f:
        w=f['trained']/f['scale']
    report={}
    for cohort in ('shifted','third'):
        sums=np.zeros(5)
        counts=0
        src={}
        for row in rows:
            if row['cohort']!=cohort:continue
            r=row['proposal_test']
            a=np.array(r['actions'])
            g=np.array(r['gain'])[:,0]
            k=np.argmax(np.asarray(r['x'])@w)
            family=(a-1)//2
            same=a==a[k]
            # Exact expected gain if choosing uniformly among tracks suggesting that edit.
            vals=np.array([g[k],g.mean(),g[family==family[k]].mean(),g[same].mean(),g[np.argmin(np.array(r['x'])[:,0])]])
            sums+=vals+r['base'][0]
            counts+=int(same.sum()>1)
            src[row['source']]=src.get(row['source'],0.)+vals[0]-vals[1]
        assert np.isclose(sums[0],summary['totals'][cohort]['trained'][0])
        report[cohort]=dict(trained=sums[0],uniform=sums[1],same_family=sums[2],same_signed_action=sums[3],
                            lowest_visual_margin=sums[4],multiple_eligible_same_action=counts,source_gain_over_random=src)
    (out/'action-audit.json').write_text(json.dumps(report,indent=2))
    for k,v in report.items():
        print(k,{name:value for name,value in v.items() if name!='source_gain_over_random'})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory')
    run(ROOT/parser.parse_args().directory)
