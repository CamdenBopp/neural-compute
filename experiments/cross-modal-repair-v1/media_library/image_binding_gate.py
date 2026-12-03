"""Check whether sparse independent verification detects a localized missing deformation."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import image_axis_binding as binding


def run():
    seed = 621873
    out = Path(tempfile.mkdtemp(prefix='binding-gate-', dir=binding.bank.ROOT))
    plan = dict(seed=seed,tasks=96,train=16,validation=[4,16,64],reference=509,test_shape=[179,103],
                cohorts=["one bend","one bend plus local tent displacement"],
                gate="accept when maximum verification error is at most one pixel per axis",
                primary="acceptance by cohort and fraction of accepted tasks with at least 99% exact held-out pixels",
                feature_bank="64 equally spaced native hinges, five projections, two channels, then tuned")
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    grid=np.column_stack([np.ones(64),-np.linspace(.18,.82,64)])
    yy,xx=np.indices(plan['test_shape'])
    scale=np.array([xx.max(),yy.max()])
    test=np.column_stack([xx.ravel(),yy.ravel()])/scale
    rows=[]
    for task in range(96):
        rng=np.random.default_rng([seed,task])
        d=rng.uniform(.1,.9)
        knot=rng.uniform(.2,.8)
        channel=int(rng.integers(2))
        levels=binding.transfer.levels(rng)
        center=rng.uniform(.25,.75)
        train=rng.integers(509,size=(16,2))/508
        valid=rng.integers(509,size=(64,2))/508
        for family in plan['cohorts']:
            def truth(x):
                t=binding.project(x,d)
                y=x.copy()
                y[:,channel]=np.interp(t,[0,knot,1],levels)
                if family==plan['cohorts'][1]:
                    y[:,channel]+=.045*np.maximum(0,1-abs(t-center)/.045)
                return y
            labels=np.rint(truth(train)*508)/508
            p=binding.choose(train,labels,grid,np.linspace(0,1,5))
            angle,ch,h,r=binding.tune(train,labels,p)
            def pred(x):
                y=x.copy()
                y[:,ch]=np.clip(binding.bank.predict(h[None],r[None],binding.project(x,angle))[0],0,1)
                return y
            errors=np.max(abs(np.rint(pred(valid)*508)-np.rint(truth(valid)*508)),axis=1)
            exact=float(np.mean(np.all(np.rint(pred(test)*scale)==np.rint(truth(test)*scale),axis=1)))
            for n in plan['validation']:
                rows.append(dict(task=task,family=family,n=n,accepted=bool(max(errors[:n])<=1),agreement=exact))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for family in plan['cohorts']:
        for n in plan['validation']:
            group=[r for r in rows if r['family']==family and r['n']==n and r['accepted']]
            print(family,n,len(group),sum(r['agreement']>=.99 for r in group))


if __name__=='__main__':
    run()
