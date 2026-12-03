"""Distinguish disagreement-driven sampling from local parameter sensitivity after restarts."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import restart_profile_search as restart
from . import staged_profile_fit as design

m=restart.m


def run():
    seed=681305
    out=Path(tempfile.mkdtemp(prefix='resolve-ridges-',dir=m.ROOT))
    plan=dict(seed=seed,tasks=48,initial=192,additional=24,pool=768,audit=4096,
              starts='one full and two 75% subset proposals, all refit on 192',
              policies=['random','committee','local design','hybrid'],
              hybrid='12 committee disagreement positions then 12 D-optimal given those positions',
              primary='strict passes after same refit of three candidates, local design vs random; max error <=.025',
              channels='known max of four nonnegative ridge profiles')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(48):
        rng=np.random.default_rng([seed,task])
        units=np.array([np.r_[m.library.sample(rng),rng.uniform(.45,1),rng.uniform(1,2.5,2)] for _ in range(4)])
        x=rng.random((192+768+4096,2))
        train,pool,test=np.split(x,[192,960])
        y=np.rint(m.pred(train,units)*255)/255
        truth=m.pred(test,units)
        candidates=[restart.initialize(train,y,np.arange(192) if i==0 else rng.choice(192,144,replace=False)) for i in range(3)]
        best=min(candidates,key=lambda w:np.mean((m.pred(train,w)-y)**2))
        forecasts=np.array([m.pred(pool,w) for w in candidates])
        spread=np.std(forecasts,axis=0)
        committee=np.argsort(-spread,kind='stable')[:24]
        first=committee[:12]
        remaining=np.setdiff1d(np.arange(len(pool)),first)
        extra=design.allocate(np.vstack([train,pool[first]]),pool[remaining],best,'max',12)
        selections={'initial':[], 'random':np.arange(24),'committee':committee,
                    'local design':design.allocate(train,pool,best,'max',24),'hybrid':np.r_[first,remaining[extra]]}
        for policy,ids in selections.items():
            p=best
            if len(ids):
                xx=np.vstack([train,pool[ids]])
                yy=np.r_[y,np.rint(m.pred(pool[ids],units)*255)/255]
                trials=[m.tune(xx,yy,w,True) for w in candidates]
                p=min(trials,key=lambda w:np.mean((m.pred(xx,w)-yy)**2))
            err=abs(m.pred(test,p)-truth)
            rows.append(dict(task=task,policy=policy,probes=list(map(int,ids)),passed=bool(max(err)<=.025),
                             maximum=float(max(err)),rmse=float(np.mean(err**2)**.5)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for policy in selections:
        g=[r for r in rows if r['policy']==policy]
        print(policy,sum(r['passed'] for r in g),round(np.median([r['maximum'] for r in g]),4),
              round(np.mean([r['rmse'] for r in g]),5))


if __name__=='__main__':
    run()
