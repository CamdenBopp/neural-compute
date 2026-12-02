"""Paired comparison of parallel and slope-changing split proposals."""
import concurrent.futures
import itertools
import json
from pathlib import Path
import tempfile

import numpy as np

from . import query_repair_specialist as query

rank=query.rank
fit=rank.study.study.route.fit
root=rank.audio.m.ROOT
SEED=703816


def alternate(bank,x,y):
    original=bank[0]
    yield original
    for anchor,other in itertools.permutations(range(4),2):
        for sign in (-1,1):
            p=original.copy()
            p[other]=p[anchor]
            p[[anchor,other],2]/=np.sqrt(2)
            p[other,:2]+=sign*np.array([-.05,.05])
            yield fit.tune(x,y,p,'rss')


def chunk(indices):
    nets=query.replicate.checkpoints()
    files=json.loads((root/'floor-holdout-hghul_du/manifest.json').read_text())
    _,coords,_=rank.audio.spectrogram(np.ones(rank.audio.RATE))
    grid={tuple(c):i for i,c in enumerate(coords)}
    rows=[]
    for i in indices:
        noise=rank.study.field.recorded(rank.study.field.DATA/files[i]['filename'])
        for scene in (2*i,2*i+1):
            for layout in query.layouts:
                d=query.replicate.layout.lesson(SEED,scene,layout,nets[scene%3],grid,noise,audit=True)
                x,y=d['train'],d['train_y']
                residual=np.maximum(y*y-fit.predict(x,d['bank'][0],'rss')**2,0)
                fy=np.sqrt(np.maximum(y*y-rank.study.floor.floor_power(x,residual,x),0))
                bg=rank.study.floor.floor_power(x,residual,d['valid'])
                slope=list(alternate(d['bank'],x,fy))
                pool=d['bank']+slope[1:]
                hits=d['h'].tolist()+[rank.study.floor.pipeline.experiment.prior.precision.counts(p,d['start'],d['end']) for p in slope[1:]]
                losses=[np.mean((np.sqrt(fit.predict(d['valid'],p,'rss')**2+bg)-d['target'])**2) for p in pool]
                groups={'parallel':list(range(25)),'slope':[0]+list(range(25,49)),
                        'mixed':[0]+[j+(24 if (scene+(j-1)//2+(j-1)%2)%2 else 0) for j in range(1,25)],
                        'union':list(range(49))}
                assert int(np.argmin(losses[:25]))==d['idx']
                row={}
                for name,group in groups.items():
                    idx=min(group,key=losses.__getitem__)
                    row[name]=dict(choice=idx,selected=hits[idx],ceiling=max(hits[j][0] for j in group))
                rows.append(dict(scene=scene,source=files[i]['src_file'],layout=layout,arms=row,hits=hits,losses=losses))
    return rows


def run():
    out=Path(tempfile.mkdtemp(prefix='slope-split-',dir=root))
    plan=dict(seed=SEED,primary='offcenter slope minus parallel 10 Hz candidate ceiling, then selected 10 Hz count on the same banks',
              controls='equal 24 attempted repairs, same anchor pairs, both endpoint displacement norms equal; central-crossing initialization vs parallel initialization, all endpoints free in refinement. Mixed splits give one signed initialization of each kind per ordered pair, balanced across scenes. Union uses twice as many attempts.',
              data='two new sweep draws per background on 30 previously used recording sources, four supplied tracks, 0 dB, three paired layouts',
              selection='same 96 validation magnitude samples, same estimated floor and MSE; report 25 Hz as secondary')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        groups=list(pool.map(chunk,[list(range(i,30,4)) for i in range(4)]))
    rows=sum(groups,[])
    (out/'results.json').write_text(json.dumps(rows))
    assert len(rows)==len({(r['scene'],r['layout']) for r in rows})==180
    summary={}
    for layout in query.layouts:
        g=[r for r in rows if r['layout']==layout]
        totals={name:np.sum([[*r['arms'][name]['selected'],r['arms'][name]['ceiling']] for r in g],axis=0).tolist() for name in g[0]['arms']}
        deltas=[]
        for source in sorted({r['source'] for r in g}):
            pair=[r['arms'] for r in g if r['source']==source]
            assert len(pair)==2
            deltas.append(np.sum([[a['slope']['selected'][0]-a['parallel']['selected'][0],a['slope']['ceiling']-a['parallel']['ceiling']] for a in pair],axis=0))
        d=np.array(deltas)
        draws=d[np.random.default_rng(7631).integers(30,size=(20000,30))].mean(1)
        summary[layout]=dict(totals=totals,columns=['selected10','selected25','ceiling10'],
                             source_bootstrap95_selected_then_ceiling=np.quantile(draws,[.025,.975],axis=0).tolist())
        print(layout,totals,flush=True)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out)


if __name__=='__main__':
    run()
