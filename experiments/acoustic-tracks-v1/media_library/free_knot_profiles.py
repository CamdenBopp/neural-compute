"""Infer projection and piecewise-linear profile from unordered spatial measurements."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import two_sided_repair_forms as prior

ROOT=prior.forms.ROOT


def project(x,d):
    return x[:,0]+d*(x[:,1]-x[:,0])


def direction(x,y):
    # Score the prediction of each interior observation when it is omitted.
    def loss(d):
        t=project(x,d)
        ids=np.argsort(t)
        t,v=t[ids],y[ids]
        alpha=(t[1:-1]-t[:-2])/np.maximum(t[2:]-t[:-2],1e-15)
        return np.mean((v[1:-1]-(v[:-2]+alpha*(v[2:]-v[:-2])))**2)
    grid=np.linspace(0,1,101)
    d=grid[np.argmin([loss(d) for d in grid])]
    for radius in (.01,.001,.0001):
        grid=np.clip(d+np.linspace(-radius,radius,21),0,1)
        d=grid[np.argmin([loss(v) for v in grid])]
    return d


def knots(t,y):
    order=np.argsort(t)
    t,y=t[order],y[order]
    selected=[0,len(t)-1]
    for _ in range(22):
        selected.sort()
        err=abs(y-np.interp(t,t[selected],y[selected]))
        j=int(np.argmax(err))
        if err[j]<=2/255:
            break
        selected.append(j)
    selected.sort()
    return t[selected],y[selected]


def run(seed=657183):
    out=Path(tempfile.mkdtemp(prefix='free-knots-',dir=ROOT))
    plan=dict(seed=seed,tasks=64,fit=[192,768],gate=32,audit=4096,cohorts=['off-grid','double peak','crossed peaks'],
              observations='uniform coordinates and 8-bit responses; peak location, count and teacher direction withheld',
              projection='minimize leave-one-out interpolation MSE over convex x/y mixtures',
              free='insert greatest interpolation residual until <=2/255 or 24 points including endpoints',
              control='same fitted projection and count of uniformly spaced knots with heights fit by least squares',
              primary='double peak, 192 probes: mean max error and audited count at .025 tolerance',
              gate_rule='at least 3 positive gate outputs and maximum discrepancy <=.025')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(64):
        rng=np.random.default_rng([seed,task])
        x=rng.random((768+32+4096,2))
        c,r,d=prior.forms.structured.study.src.sample(rng)
        t=(project(x,d)-c)/r
        p,q=rng.uniform(1,2.5,2)
        base=np.maximum(0,1-abs(t))**np.where(t<0,p,q)
        for cohort in plan['cohorts']:
            truth=base.copy()
            if cohort!='off-grid':
                other=(project(x,(d+.5)%1)-c)/r if cohort=='crossed peaks' else t
                truth=np.maximum(truth,.6*np.maximum(0,1-abs(other-1.6)))
            y=np.rint(truth*255)/255
            for n in plan['fit']:
                estimate=direction(x[:n],y[:n])
                for arm,angle in [('free',estimate),('uniform',estimate),('true-direction',d)]:
                    v=project(x[:n],angle)
                    k,h=knots(v,y[:n])
                    if arm=='uniform':
                        k=np.linspace(v.min(),v.max(),len(k))
                        eye=np.eye(len(k))
                        z=np.column_stack([np.interp(v,k,col) for col in eye])
                        h=np.linalg.lstsq(z,y[:n],rcond=None)[0]
                    pred=np.clip(np.interp(project(x[768:],angle),k,h),0,1)
                    gate=abs(pred[:32]-y[768:800])
                    err=abs(pred[32:]-truth[800:])
                    rows.append(dict(task=task,cohort=cohort,n=n,arm=arm,angle=float(angle),true_direction=d,
                                     knots=k.tolist(),heights=h.tolist(),rmse=float(np.mean(err**2)**.5),
                                     maximum=float(max(err)),good=bool(max(err)<=.025),
                                     accepted=bool(np.count_nonzero(y[768:800])>=3 and max(gate)<=.025)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for cohort in plan['cohorts']:
        for n in plan['fit']:
            for arm in ('free','uniform','true-direction'):
                group=[s for s in rows if (s['cohort'],s['n'],s['arm'])==(cohort,n,arm)]
                print(cohort,n,arm,round(np.mean([s['maximum'] for s in group]),4),
                      sum(s['good'] for s in group),sum(s['accepted'] for s in group),
                      round(np.median([len(s['knots']) for s in group]),1))


if __name__=='__main__':
    run()
