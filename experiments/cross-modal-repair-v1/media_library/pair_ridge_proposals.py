"""Seed spatial ridge hypotheses from pairs of unexplained bright training coordinates."""
import argparse
import itertools
import json
import tempfile
from pathlib import Path

import numpy as np

from . import restart_profile_search as restart

m=restart.m
N=len(m.library.GRID)


def hypotheses(x,y,other,rng):
    # Equal projected positions give d = delta_x / (delta_x - delta_y).
    i,j=np.triu_indices(len(y),1)
    dx,dy=(x[i]-x[j]).T
    denom=dx-dy
    direction=np.divide(dx,denom,out=np.full_like(dx,-1.),where=abs(denom)>1e-8)
    center=x[i,0]+direction*(x[i,1]-x[i,0])
    unexplained=np.maximum(y-other,0)
    weight=np.minimum(unexplained[i],unexplained[j])**2
    weight*=np.exp(-abs(y[i]-y[j])/.12)*np.minimum(1,abs(denom)/.25)
    weight*=((direction>=0)&(direction<=1)&(center>=.1)&(center<=.9))
    if weight.sum()==0:
        return m.library.GRID.copy()
    pair=rng.choice(len(i),N,replace=True,p=weight/weight.sum())
    return np.column_stack([center[pair],rng.uniform(.025,.1,N),direction[pair]])


def propose(x,y,other,shapes):
    f=m.library.prior.response(x,shapes)
    mask=y>other+1/510
    amp=np.clip((f[mask].T@y[mask])/np.maximum((f[mask]**2).sum(0),1e-12),.05,1.1)
    loss=np.mean((np.maximum(other[:,None],f*amp)-y[:,None])**2,axis=0)
    idx=int(np.argmin(loss))
    return np.r_[shapes[idx],amp[idx],1.,1.]


def fit(x,y,policy,seed,task):
    params=np.empty((0,6))
    for slot in range(4):
        rng=np.random.default_rng([seed,666,task,slot])
        other=m.pred(x,params) if slot else np.zeros(len(x))
        if policy=='grid':
            shapes=m.library.GRID
        elif policy=='uniform':
            shapes=rng.uniform([.2,.025,0],[.8,.1,1],size=(N,3))
        elif policy=='jitter':
            shapes=np.clip(m.library.GRID+rng.uniform([-.02,-.015,-.0625],[.02,.015,.0625],size=(N,3)),
                           [.2,.025,0],[.8,.1,1])
        else:
            shapes=hypotheses(x,y,other,rng)
            if policy=='center-only':
                shapes[:,2]=rng.uniform(0,1,N)
            if policy=='direction-only':
                shapes[:,0]=rng.uniform(.2,.8,N)
            if policy=='shuffled':
                shapes[:,2]=rng.permutation(shapes[:,2])
            if policy=='mixed':
                half=N//2
                shapes=np.vstack([m.library.GRID[rng.choice(N,half,replace=False)],shapes[:half]])
        unit=propose(x,y,other,shapes)
        params=m.tune(x,y,np.vstack([params,unit]),False)
    return m.tune(x,y,params,True)


def run(seed,tasks,continuous=False,marginals=False):
    out=Path(tempfile.mkdtemp(prefix='pair-proposals-',dir=m.ROOT))
    plan=dict(seed=seed,tasks=tasks,training=192,audit=4096,count=4,candidates_per_slot=N,
              arms=['grid','paired','shuffled','mixed'],primary='paired vs shuffled strict audit passes; compare against grid',
              controls='same amplitude ranking, symmetric geometry stages and final flexible refinement; shuffled permutes candidate directions at each step',
              diagnostic='minimum-L1 permutation of individual responses evaluated offline on audit coordinates; mean number of components with peak absolute discrepancy <=.025')
    if continuous:
        plan.update(arms=['grid','paired','shuffled','uniform','jitter'],
                    primary='fresh cohort, paired vs label-independent continuous uniform proposals and jittered grid; same 432 candidates per slot')
    if marginals:
        plan.update(arms=['uniform','center-only','direction-only','shuffled','paired'],
                    primary='separate data-derived center and direction marginal proposals on fresh observations and geometries')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(tasks):
        rng=np.random.default_rng([seed,task])
        units=np.array([np.r_[m.library.sample(rng),rng.uniform(.45,1),rng.uniform(1,2.5,2)] for _ in range(4)])
        xy=rng.random((4288,2))
        truth=m.responses(xy,units)
        y=np.rint(truth[:192].max(1)*255)/255
        for arm in plan['arms']:
            params=fit(xy[:192],y,arm,seed,task)
            preds=m.responses(xy[192:],params)
            delta=abs(preds.max(1)-truth[192:].max(1))
            gaps=abs(preds[:,:,None]-truth[192:,None,:])
            cost=gaps.mean(0)
            ordering=min(itertools.permutations(range(4)),key=lambda p:cost[np.arange(4),p].sum())
            rows.append(dict(task=task,arm=arm,passed=bool(delta.max()<=.025),
                             maximum=float(delta.max()),rmse=float(np.mean(delta**2)**.5),
                             recovered=int((gaps.max(0)[np.arange(4),ordering]<=.025).sum()),
                             training=float(np.mean((m.pred(xy[:192],params)-y)**2))))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for arm in plan['arms']:
        g=[r for r in rows if r['arm']==arm]
        print(arm,sum(r['passed'] for r in g),sum(r['recovered'] for r in g),round(np.mean([r['rmse'] for r in g]),5))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--seed',type=int,default=893265)
    parser.add_argument('--tasks',type=int,default=48)
    parser.add_argument('--continuous',action='store_true')
    parser.add_argument('--marginals',action='store_true')
    args=parser.parse_args()
    run(args.seed,args.tasks,args.continuous,args.marginals)
