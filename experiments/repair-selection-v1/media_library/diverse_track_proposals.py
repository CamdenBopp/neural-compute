"""Matched acoustic proposal budgets with index and frequency-path diversification."""
import argparse
import json
import tempfile
from pathlib import Path

import numpy as np

from . import acoustic_curriculum as cur

search=cur.search
SOURCE=cur.audio.m.ROOT/'acoustic-curriculum-ictwifuh'


def select(rng,weights,cell,policy):
    n=len(weights)
    prob=weights/weights.sum()
    if policy=='replacement':
        return rng.choice(n,32,p=prob)
    order=np.argsort(rng.exponential(size=n)/np.maximum(prob,1e-30),kind='stable')
    if policy=='spread':
        # One candidate per occupied cell per round, preserving weighted priority.
        seen={}
        rounds=[]
        for idx in order:
            key=tuple(cell[idx])
            rounds.append(seen.get(key,0))
            seen[key]=rounds[-1]+1
        order=order[np.argsort(rounds,kind='stable')]
    return np.resize(order,32)


def grow(x,y,p,rng,net,policy,width):
    base=search.fit.predict(x,p,'rss') if len(p) else np.zeros(len(x))
    pack=cur.learner.pool(x,y,base,rng)
    if pack is None:
        a=rng.uniform(.15,1,32)
        endpoints=np.column_stack([a,a-rng.uniform(0,.8,32)])
        chosen=np.arange(32)
    else:
        c,d,features,_=pack
        d=np.maximum(d,1e-6)
        endpoints=np.column_stack([c/d,(c-1+d)/d]).clip(-.2,1.2)
        weights=cur.learner.probabilities(features[:,:9],net)**4
        chosen=select(rng,weights,np.floor(endpoints*1000/width).astype(int),policy)
    candidates=np.column_stack([endpoints[chosen],np.ones(32)])
    occupied=len(np.unique(np.floor(candidates[:,:2]*1000/width).astype(int),axis=0))
    result=search.fit_candidates(x,y,p,base,candidates)
    return result,occupied


def run(seed=916230,width=25):
    out=Path(tempfile.mkdtemp(prefix='diverse-tracks-',dir=cur.audio.m.ROOT))
    plan=dict(source=SOURCE.name,seed=seed,mixtures_per_repeat=32,repeats=3,proposals=32,cell_width_hz=width,
              arms=['replacement','unique-index','spread'],checkpoints=['image','small-audio-repeated'],
              primary='track recovery, path spreading vs replacement with image curriculum; unique-index vs spread isolates grouping',
              details='same eligible pair pool construction and RSS fitter; use weighted ordering without replacement and prefer one entry per start/end frequency cell before second entries')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for rep in range(3):
        nets={}
        for name in plan['checkpoints']:
            with np.load(SOURCE/f'{rep}-{name}.npz') as f:
                nets[name]=dict(f)
        for task in range(plan['mixtures_per_repeat']):
            pts,obs,_,start,end=cur.measurements(seed+rep,task)
            for name,net in nets.items():
                for policy in plan['arms']:
                    p=np.empty((0,3));occupied=[]
                    for slot in range(4):
                        rng=np.random.default_rng([91852,task,slot])
                        p,num=grow(pts[:192],obs[:192],p,rng,net,policy,width)
                        occupied.append(num)
                    p=search.fit.tune(pts[:192],obs[:192],p,'rss')
                    err=search.fit.errors(p,start,end)
                    rows.append(dict(rep=rep,task=task,checkpoint=name,policy=policy,
                                     occupied=occupied,recovered=int(sum(err<=25)),mae=float(err.mean())))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for name in nets:
        for policy in plan['arms']:
            g=[r for r in rows if (r['checkpoint'],r['policy'])==(name,policy)]
            print(name,policy,sum(r['recovered'] for r in g),sum(r['recovered']==4 for r in g),
                  round(np.mean([r['occupied'] for r in g]),2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--seed',type=int,default=916230)
    parser.add_argument('--width',type=int,default=25)
    args=parser.parse_args()
    run(args.seed,args.width)
