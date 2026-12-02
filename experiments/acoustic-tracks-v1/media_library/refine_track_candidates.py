"""Compare one versus multiple locally refined hypotheses per acoustic growth stage."""
import json
import tempfile
from pathlib import Path
from time import perf_counter

import numpy as np

from . import diverse_track_proposals as div

cur=div.cur
fit=div.search.fit


def advance(x,y,p,rng,net,policy):
    base=fit.predict(x,p,'rss') if len(p) else np.zeros(len(x))
    pack=cur.learner.pool(x,y,base,rng)
    if pack is None:
        a=rng.uniform(.15,1,32)
        endpoints=np.column_stack([a,a-rng.uniform(0,.8,32)])
    else:
        c,d,f,_=pack
        w=cur.learner.probabilities(f[:,:9],net)**4
        idx=rng.choice(len(w),32,p=w/w.sum())
        d=np.maximum(d[idx],1e-6)
        endpoints=np.column_stack([c[idx]/d,(c[idx]-1+d)/d]).clip(-.2,1.2)
    candidates=np.column_stack([endpoints,np.ones(32)])
    fields=fit.fields(x,candidates)
    residual=np.sqrt(np.maximum(y*y-base*base,0))
    candidates[:,2]=np.clip(residual@fields/np.maximum((fields**2).sum(0),1e-12),.001,1.5)
    pred=np.sqrt(base[:,None]**2+(fields*candidates[:,2])**2)
    order=np.argsort(((pred-y[:,None])**2).mean(0),kind='stable')
    keep=[];seen=set()
    for i in order:
        key=tuple(np.floor(endpoints[i]*40)) if policy=='three bins' else tuple(endpoints[i])
        if key not in seen:
            seen.add(key);keep.append(i)
        if len(keep)==(1 if policy=='one' else 3):
            break
    trials=[fit.tune(x,y,np.vstack([p,candidates[i]]),'rss') for i in keep]
    idx=np.argmin([np.mean((fit.predict(x,v,'rss')-y)**2) for v in trials])
    return trials[idx],int(idx)


def run():
    out=Path(tempfile.mkdtemp(prefix='refine-tracks-',dir=cur.audio.m.ROOT))
    plan=dict(seed=299846,replicates=3,scenes_per_rep=24,observations=192,proposals=32,
              policies=['one','three distinct','three bins'],checkpoint='image then small audio',
              primary='complete mixtures and matched tracks when refining up to three distinct candidates vs one; exploratory binning at 25 Hz',
              selection='choose least full training error after numerical refinement; same labels but extra optimization')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for rep in range(3):
        with np.load(div.SOURCE/f'{rep}-image.npz') as f:
            net=dict(f)
        for task in range(24):
            pts,obs,_,start,end=cur.measurements(plan['seed']+rep,task)
            for policy in plan['policies']:
                p=np.empty((0,3));picks=[]
                begin=perf_counter()
                for slot in range(4):
                    p,idx=advance(pts[:192],obs[:192],p,np.random.default_rng([91852,task,slot]),net,policy)
                    picks.append(idx)
                p=fit.tune(pts[:192],obs[:192],p,'rss')
                elapsed=perf_counter()-begin
                e=fit.errors(p,start,end)
                rows.append(dict(rep=rep,task=task,policy=policy,recovered=int(sum(e<=25)),mae=float(e.mean()),
                                 choices=picks,seconds=elapsed,training_mse=float(np.mean((fit.predict(pts[:192],p,'rss')-obs[:192])**2))))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for policy in plan['policies']:
        g=[r for r in rows if r['policy']==policy]
        print(policy,sum(r['recovered'] for r in g),sum(r['recovered']==4 for r in g),
              round(np.median([r['mae'] for r in g]),2),round(np.mean([r['seconds'] for r in g]),3))


if __name__=='__main__':
    run()
