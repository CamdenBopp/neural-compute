"""Summarize the predeclared curriculum contrast at the recording-source level."""
import argparse
import json
from pathlib import Path

import numpy as np


def run(out):
    rows=json.loads((out/'results.json').read_text())
    assert len(rows)==len({(r['scene'],r['layout']) for r in rows})==180
    replay=json.loads((out/'central-results.json').read_text())
    by={(r['scene'],r['layout']):r for r in replay}
    assert len(replay)==len(by)==len(rows)
    for r in rows:
        extra=by[r['scene'],r['layout']]
        assert extra['hits']==r['hits']
        r['central']=extra['central']
        r['choices']['weakest_support']=extra['idx']
    layouts={}
    for name in ('parallel','offcenter','near'):
        g=[r for r in rows if r['layout']==name]
        totals={arm:np.sum([r['hits'][r['choices'][arm]] for r in g],axis=0).tolist() for arm in g[0]['choices']}
        central={arm:sum(r['central'][r['choices'][arm]] for r in g) for arm in g[0]['choices']}
        sources=sorted({r['source'] for r in g})
        assert len(sources)==30
        deltas={}
        for source in sources:
            pair=[r for r in g if r['source']==source]
            assert len(pair)==2
            for modality in ('image','audio'):
                delta=sum(r['hits'][r['choices'][modality+'_balanced']][0]-
                          r['hits'][r['choices'][modality+'_parallel']][0] for r in pair)
                deltas.setdefault(modality,[]).append(delta)
        deltas['image_minus_audio']=np.subtract(deltas['image'],deltas['audio']).tolist()
        stats={}
        for key,ds in deltas.items():
            d=np.array(ds)
            samples=np.random.default_rng(89237).choice(d,(20000,len(d))).mean(1)
            stats[key]=dict(gain=int(d.sum()),win_tie_loss=[int(sum(d>0)),int(sum(d==0)),int(sum(d<0))],
                            mean_per_eight=float(d.mean()),interval=np.quantile(samples,[.025,.975]).tolist())
        layouts[name]=dict(totals=totals,central=central,ceiling=sum(max(h[0] for h in r['hits']) for r in g),contrasts=stats)
        print(name,totals,stats['image'],stats['audio'],flush=True)
    (out/'summary.json').write_text(json.dumps(layouts,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    run(parser.parse_args().directory)
