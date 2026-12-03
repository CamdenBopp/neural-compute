"""Separate search failures from sparse measurement failures in two-ridge fitting."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import crossed_profile_growth as m


def proposal(x,y,op,flexible):
    first=m.tune(x,y,m.initial(x,y,np.zeros(len(y)))[None],flexible)
    initial=m.initial(x,y,m.pred(x,first))
    params=m.tune(x,y,np.vstack([first,initial]),flexible,op)
    return m.tune(x,y,params,True,op)


def sensitivity(x,params,op):
    base=m.pred(x,params,op)
    cols=[]
    for i in range(params.size):
        trial=params.copy()
        trial.flat[i]+=1e-6
        cols.append((m.pred(x,trial,op)-base)/1e-6)
    return np.column_stack(cols)


def allocate(train,pool,params,op,n=24):
    # Regularized local D-optimal design, refreshed inverse after each selected row.
    ref=sensitivity(train,params,op)
    J=sensitivity(pool,params,op)
    inv=np.linalg.inv(ref.T@ref+1e-5*np.eye(ref.shape[1]))
    ids=[]
    for _ in range(n):
        scores=np.sum((J@inv)*J,axis=1)
        scores[ids]=-np.inf
        idx=int(np.argmax(scores))
        ids.append(idx)
        v=inv@J[idx]
        inv-=np.outer(v,v)/(1+J[idx]@v)
    return ids


def run():
    out=Path(tempfile.mkdtemp(prefix='staged-ridges-',dir=m.ROOT))
    plan=dict(seed=748215,tasks=64,fit=192,extra=24,pool=512,audit=4096,
              primary="strict audit passes, staged versus direct on fixed 192 observations with generating operator supplied",
              controls="same grid and numerical solver, final extra flexible tune in both arms; teacher-weight start diagnostic",
              followup="select lower training MSE of direct and staged; compare 24 random vs Jacobian D-optimal locations then refit",
              cohorts=['max','sum'],threshold=.025)
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(64):
        rng=np.random.default_rng([plan['seed'],task])
        x=rng.random((192+512+4096,2))
        c,r,d=m.library.sample(rng)
        units=np.array([[c,r,d,1,*rng.uniform(1,2.5,2)],[c+1.6*r,r,(d+.5)%1,.6,1,1]])
        for op in plan['cohorts']:
            truth=m.pred(x,units,op)
            y=np.rint(truth[:704]*255)/255
            train=x[:192]
            direct=proposal(train,y[:192],op,True)
            staged=proposal(train,y[:192],op,False)
            best=min([direct,staged],key=lambda p:np.mean((m.pred(train,p,op)-y[:192])**2))
            arms={'direct':direct,'staged':staged,'best-fit':best,'teacher-start':m.tune(train,y[:192],units,True,op)}
            for name,ids in [('random24',np.arange(24)),('design24',allocate(train,x[192:704],best,op))]:
                all_ids=np.r_[np.arange(192),192+np.array(ids)]
                arms[name]=m.tune(x[all_ids],y[all_ids],best,True,op)
            for name,p in arms.items():
                err=abs(m.pred(x[704:],p,op)-truth[704:])
                rows.append(dict(task=task,op=op,arm=name,params=p.tolist(),maximum=float(err.max()),
                                 rmse=float(np.mean(err**2)**.5),passed=bool(err.max()<=.025)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for op in plan['cohorts']:
        for name in arms:
            g=[r for r in rows if r['op']==op and r['arm']==name]
            print(op,name,sum(r['passed'] for r in g),round(np.mean([r['rmse'] for r in g]),5))


if __name__=='__main__':
    run()
