"""Compare alternate four-ridge initializations at a fixed observation budget."""
import json
from pathlib import Path
import tempfile
from time import perf_counter

import numpy as np

from . import rebuild_profile_component as previous

m=previous.m


def initialize(x,y,ids):
    # Only the symmetric backbone is needed until all four slots exist.
    xx,yy=x[ids],y[ids]
    params=np.empty((0,6))
    for _ in range(4):
        background=m.pred(xx,params) if len(params) else np.zeros(len(yy))
        new=m.initial(xx,yy,background)
        params=m.tune(xx,yy,np.vstack([params,new]),False)
    if len(ids)!=len(y):
        params=m.tune(x,y,params,False)
    return m.tune(x,y,params,True)


def run(seed=871203,tasks=48):
    out=Path(tempfile.mkdtemp(prefix='ridge-restarts-',dir=m.ROOT))
    plan=dict(seed=seed,tasks=tasks,count=4,observations=192,audit=4096,
              starts='one full start, four independently drawn 75% subsets for proposal, refit all on full data',
              controls='single full start; replace each component; diagnostic best strict audit within same restart pool',
              selective='run four extra starts only if initial training RMSE > 1/255; select smallest full training MSE',
              primary='strict passes over independent coordinates vs full-data single start; report measured solver seconds',
              threshold=.025)
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(tasks):
        rng=np.random.default_rng([seed,task])
        units=np.array([np.r_[m.library.sample(rng),rng.uniform(.45,1),rng.uniform(1,2.5,2)] for _ in range(4)])
        xy=rng.random((192+4096,2))
        truth=m.pred(xy,units)
        x=xy[:192]
        y=np.rint(truth[:192]*255)/255
        candidates=[]
        for start in range(5):
            ids=np.arange(192) if start==0 else rng.choice(192,144,replace=False)
            clock=perf_counter()
            params=initialize(x,y,ids)
            elapsed=perf_counter()-clock
            candidates.append((params,elapsed))
        clock=perf_counter()
        revised,_=previous.replace(x,y,candidates[0][0])
        candidates.append((revised,perf_counter()-clock))
        losses=[float(np.mean((m.pred(x,p)-y)**2)) for p,_ in candidates]
        maxerr=[float(max(abs(m.pred(xy[192:],p)-truth[192:]))) for p,_ in candidates]
        best=int(np.argmin(losses[:5]))
        trigger=losses[0]>(1/255)**2
        choices={'single':(0,[0]),'replace':(5,[0,5]),'all-starts':(best,list(range(5))),
                 'triggered':(best if trigger else 0,list(range(5)) if trigger else [0]),
                 'audit-oracle':(int(np.argmin(maxerr[:5])),list(range(5)))}
        for arm,(idx,used) in choices.items():
            rows.append(dict(task=task,arm=arm,choice=idx,triggered=bool(trigger),
                             seconds=sum(candidates[k][1] for k in used),start_rmse=float(np.sqrt(losses[0])),
                             passed=maxerr[idx]<=.025,maximum=maxerr[idx],train_mse=losses[idx]))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for arm in choices:
        group=[r for r in rows if r['arm']==arm]
        print(arm,sum(r['passed'] for r in group),sum(r['triggered'] for r in group),
              round(np.mean([r['seconds'] for r in group]),3),round(np.median([r['maximum'] for r in group]),4))


if __name__=='__main__':
    run()
