"""Paired bootstrap over training curricula and held-out background sources."""
import argparse
import json
from pathlib import Path

import numpy as np


def audit(out):
    seeds=json.loads((out/'protocol.json').read_text())['seeds']
    rows=json.loads((out/'results.json').read_text())
    assert len(rows)==len({(r['scene'],r['layout']) for r in rows})==180
    sources=sorted({r['source'] for r in rows})
    assert len(sources)==30 and len(seeds)==5
    rng=np.random.default_rng(6712)
    sampled_seeds=rng.integers(5,size=(20000,5,1))
    sampled_sources=rng.integers(30,size=(20000,1,30))
    summary={}
    for layout in ('parallel','offcenter','near'):
        g=[r for r in rows if r['layout']==layout]
        totals={k:np.sum([r['outcomes'][k] for r in g],axis=0).tolist() for k in g[0]['outcomes']}
        d=np.zeros((5,30,3))
        for i,seed in enumerate(seeds):
            for j,src in enumerate(sources):
                pair=[r for r in g if r['source']==src]
                assert len(pair)==2
                d[i,j]=sum(np.subtract(r['outcomes'][f'{seed}-balanced'],r['outcomes'][f'{seed}-parallel']) for r in pair)
        draws=d[sampled_seeds,sampled_sources].mean((1,2))
        summary[layout]=dict(totals=totals,difference_per_seed=d.sum(1).tolist(),
                             average_difference_per_recording=d.mean((0,1)).tolist(),
                             percentile95=np.quantile(draws,[.025,.975],axis=0).tolist())
        print(layout,d.sum(1).astype(int).tolist(),summary[layout]['percentile95'])
    (out/'summary.json').write_text(json.dumps(summary,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    audit(p.parse_args().out)
