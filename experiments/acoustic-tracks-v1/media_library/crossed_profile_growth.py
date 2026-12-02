"""Fit one or two independent spatial ridges from their combined response."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import empty_repair_library as library

ROOT=library.prior.ROOT
LOW=np.array([.05,.012,0,.05,.65,.65])
HIGH=np.array([.95,.18,1,1.1,3.5,3.5])


def responses(x,params):
    c,r,d,h,p,q=params.T
    signed=(x[:,:1]+(x[:,1:]-x[:,:1])*d-c)/r
    return h*np.maximum(0,1-abs(signed))**np.where(signed<0,p,q)


def pred(x,params,combiner="max"):
    values=responses(x,params)
    return values.max(1) if combiner=="max" else values.sum(1).clip(0,1)


def initial(x,y,other):
    f=library.prior.response(x,library.GRID)
    mask=y>other+1/510
    a=np.clip((f[mask].T@y[mask])/np.maximum((f[mask]**2).sum(0),1e-12),.05,1.1)
    err=np.mean((np.maximum(other[:,None],f*a)-y[:,None])**2,0)
    idx=np.argmin(err)
    return np.r_[library.GRID[idx],a[idx],1.,1.]


def tune(x,y,start,flexible,combiner="max"):
    params=start.copy()
    indices=[(row,j) for row in range(len(start)) for j in range(6 if flexible else 4)]
    for _ in range(45):
        v=pred(x,params,combiner)
        err=y-v
        derivatives=[]
        for row,j in indices:
            delta=params.copy()
            delta[row,j]+=1e-6
            derivatives.append((pred(x,delta,combiner)-v)/1e-6)
        step=np.linalg.lstsq(np.column_stack(derivatives),err,rcond=1e-7)[0]
        update=np.zeros_like(params)
        for (row,j),change in zip(indices,step):
            update[row,j]=change
        for scale in (1,.5,.25,.125,.0625,.03125):
            trial=np.clip(params+scale*update,LOW,HIGH)
            if np.mean((pred(x,trial,combiner)-y)**2)<np.mean(err**2)*(1-1e-9):
                params=trial
                break
        else:
            break
    return params


def fit(x,y,count,flexible):
    params=tune(x,y,initial(x,y,np.zeros(len(y)))[None],flexible)
    if count==2:
        extra=initial(x,y,pred(x,params))
        params=tune(x,y,np.vstack([params,extra]),flexible)
    return params


def run():
    seed=419327
    out=Path(tempfile.mkdtemp(prefix='crossed-growth-',dir=ROOT))
    plan=dict(seed=seed,tasks=48,fit=192,select=32,audit=4096,
              families=['single','crossed tents','crossed asymmetric','additive'],
              models=['one','two fixed','two flexible','selected','separate targets'],
              select_rule='keep flexible two-ridge model if validation MSE improves by >(.01)^2 over one flexible ridge',
              primary='crossed asymmetric cases with max audit error <=.025; secondary RMSE and validation growth on single profiles',
              solver='greedy grid initialization; joint bounded Gauss-Newton; max combiner; flanks have independent exponents when flexible')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(48):
        rng=np.random.default_rng([seed,task])
        x=rng.random((4320,2))
        c,r,d=library.sample(rng)
        p,q=rng.uniform(1,2.5,2)
        for family in plan['families']:
            units=np.array([[c,r,d,1,p,q],[c+1.6*r,r,(d+.5)%1,.6,1,1]])
            if family=='single':
                units=units[:1]
            if family=='crossed tents':
                units[:,4:]=1
            components=responses(x,units)
            truth=components.max(1) if family!='additive' else components.sum(1).clip(0,1)
            y=np.rint(truth[:224]*255)/255
            train=x[:192]
            one=fit(train,y[:192],1,True)
            flex=tune(train,y[:192],np.vstack([one,initial(train,y[:192],pred(train,one))]),True)
            fixed=fit(train,y[:192],2,False)
            separate=np.vstack([fit(train,np.rint(v[:192]*255)/255,1,True) for v in components.T])
            v=x[192:224]
            grow=np.mean((y[192:]-pred(v,one))**2)-np.mean((y[192:]-pred(v,flex))**2)>.0001
            for arm,model in zip(plan['models'],[one,fixed,flex,flex if grow else one,separate]):
                err=abs(pred(x[224:],model)-truth[224:])
                rows.append(dict(task=task,family=family,arm=arm,units=len(model),params=model.tolist(),
                                 rmse=float(np.mean(err**2)**.5),maximum=float(err.max()),passed=bool(err.max()<=.025)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for family in plan['families']:
        for arm in plan['models']:
            group=[r for r in rows if (r['family'],r['arm'])==(family,arm)]
            print(family,arm,sum(r['passed'] for r in group),round(np.mean([r['rmse'] for r in group]),4),sum(r['units']==2 for r in group))


if __name__=='__main__':
    run()
