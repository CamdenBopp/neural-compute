"""Learn candidate sampling weights, comparing latent and numerical supervision."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import pair_ridge_proposals as prior

m=prior.m
POOL=768


def scene(seed,task,n):
    rng=np.random.default_rng([seed,task])
    units=np.array([np.r_[m.library.sample(rng),rng.uniform(.45,1),rng.uniform(1,2.5,2)] for _ in range(4)])
    x=rng.random((n,2))
    return units,x,np.rint(m.pred(x,units)*255)/255


def pool(x,y,other,rng):
    i,j=np.triu_indices(len(x),1)
    dx,dy=(x[i]-x[j]).T
    direction=np.divide(dx,dx-dy,out=np.full_like(dx,-1.),where=abs(dx-dy)>1e-8)
    c=x[i,0]+direction*(x[i,1]-x[i,0])
    residual=y-other
    valid=np.flatnonzero((direction>=0)&(direction<=1)&(c>=.1)&(c<=.9)&(residual[i]>0)&(residual[j]>0))
    if not len(valid):
        return None
    take=rng.choice(valid,min(POOL,len(valid)),replace=False)
    a,b=i[take],j[take]
    h=np.minimum(residual[a],residual[b])**2*np.exp(-abs(y[a]-y[b])/.12)*np.minimum(1,abs(dx[take]-dy[take])/.25)
    features=np.column_stack([np.minimum(y[a],y[b]),abs(y[a]-y[b]),np.minimum(residual[a],residual[b]),
                              abs(residual[a]-residual[b]),abs(dx[take]-dy[take]),direction[take],
                              abs(direction[take]-.5),c[take],abs(c[take]-.5),np.log(h+1e-10)/10])
    return c[take],direction[take],features,h


def collect():
    xx=[]; yy=[]
    for task in range(300):
        rng=np.random.default_rng([847513,task])
        units,x,y=scene(719468,task,384)
        # Simulate partial explanations using randomly retained, perturbed teacher slots.
        k=task%4
        kept=units[:k].copy()
        if k:
            kept[:,:3]+=rng.normal(size=(k,3))*[.008,.004,.015]
        other=m.pred(x,kept) if k else np.zeros(len(x))
        pack=pool(x[:192],y[:192],other[:192],rng)
        if pack is None:
            continue
        c,d,f,_=pack
        # Label one: close to an unseen generating ridge. Label two: proposal
        # explains the numerical residual on independent points with no shape IDs.
        distance=((c[:,None]-units[None,k:,0])/.035)**2+((d[:,None]-units[None,k:,2])/.09)**2
        geometric=(distance.min(1)<1).astype(float)
        shapes=np.column_stack([c,np.full(len(c),.055),d])
        atoms=m.library.prior.response(x[192:],shapes)
        target=y[192:]; base=other[192:]
        mask=target>base+1/510
        amp=np.clip((target[mask]@atoms[mask])/np.maximum((atoms[mask]**2).sum(0),1e-10),.05,1.1)
        err=((target[:,None]-np.maximum(base[:,None],atoms*amp))**2).mean(0)
        numerical=(err<=np.quantile(err,.1)).astype(float)
        xx.append(f);yy.append(np.column_stack([geometric,numerical]))
    return np.vstack(xx),np.vstack(yy)


def train(x,y,seed,steps=1200,initial=None,normalization=None):
    rng=np.random.default_rng(seed)
    mu,sd=(x.mean(0),x.std(0)+1e-6) if normalization is None else normalization
    x=(x-mu)/sd
    params=[rng.normal(0,.2,(x.shape[1],24)),np.zeros(24),rng.normal(0,.2,24),np.zeros(1)]
    if initial is not None:
        params=[initial[key].copy() for key in ("w","b","v","bias")]
    mom=[np.zeros_like(p) for p in params];var=[v.copy() for v in mom]
    for step in range(1,steps+1):
        ids=rng.integers(len(x),size=512)
        z=x[ids];hidden=np.tanh(z@params[0]+params[1])
        error=(1/(1+np.exp(-np.clip(hidden@params[2]+params[3],-35,35)))-y[ids])/len(ids)
        grad=error[:,None]*params[2]*(1-hidden**2)
        for j,g in enumerate((z.T@grad,grad.sum(0),hidden.T@error,np.array([error.sum()]))):
            mom[j]=.9*mom[j]+.1*g;var[j]=.999*var[j]+.001*g*g
            params[j]-=.003*mom[j]/(1-.9**step)/(np.sqrt(var[j]/(1-.999**step))+1e-8)
    return dict(mu=mu,sd=sd,w=params[0],b=params[1],v=params[2],bias=params[3])


def probabilities(features,net):
    h=np.tanh(((features-net['mu'])/net['sd'])@net['w']+net['b'])
    return 1/(1+np.exp(-np.clip(h@net['v']+net['bias'],-35,35)))


def run(source=None,budget=432):
    out=Path(tempfile.mkdtemp(prefix='learned-pairs-',dir=m.ROOT))
    plan=dict(train_seed=719468,train_scenes=300,test_seed=249137,tasks=96,observations=192,
              eligible_pair_pool=POOL,candidates=432,arms=['heuristic','geometric','numerical','uniform-pair'],
              labels='geometry closeness to unaccounted teacher slots or top decile independent numerical fit with width .055',
              training_states='zero to three perturbed true slots; test states entirely learner generated',
              primary='end-to-end .025 maximum error pass count on 4096 unseen coordinates; same pool construction, downstream scoring and optimizer')
    if source is not None:
        plan.update(checkpoint_source=source.name,test_seed=829415,candidates=budget,
                    primary='frozen proposal rules under smaller budgets on identical fresh episodes')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets={}
    if source is None:
        data,labels=collect()
        for j,name in enumerate(['geometric','numerical']):
            np.savez(out/f'{name}.npz',**train(data,labels[:,j],34129))
    for name in ('geometric','numerical'):
        with np.load((source or out)/f'{name}.npz') as f:
            nets[name]=dict(f)
    rows=[]
    for task in range(96):
        units,x,y=scene(plan['test_seed'],task,4288)
        truth=m.pred(x[192:],units)
        for arm in plan['arms']:
            params=np.empty((0,6))
            for slot in range(4):
                rng=np.random.default_rng([189365,task,slot])
                other=m.pred(x[:192],params) if slot else np.zeros(192)
                pack=pool(x[:192],y[:192],other,rng)
                if pack is None:
                    shapes=m.library.GRID if budget==prior.N else m.library.GRID[rng.choice(prior.N,budget,replace=False)]
                else:
                    c,d,features,hw=pack
                    w=probabilities(features,nets[arm]) if arm in nets else hw if arm=='heuristic' else np.ones(len(hw))
                    ids=rng.choice(len(w),budget,p=w/w.sum())
                    shapes=np.column_stack([c[ids],rng.uniform(.025,.1,budget),d[ids]])
                new=prior.propose(x[:192],y[:192],other,shapes)
                params=m.tune(x[:192],y[:192],np.vstack([params,new]),False)
            params=m.tune(x[:192],y[:192],params,True)
            err=abs(m.pred(x[192:],params)-truth)
            rows.append(dict(task=task,arm=arm,passed=bool(err.max()<=.025),rmse=float(np.mean(err**2)**.5),maximum=float(err.max())))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for arm in plan['arms']:
        g=[r for r in rows if r['arm']==arm]
        print(arm,sum(r['passed'] for r in g),round(np.mean([r['rmse'] for r in g]),5))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path)
    parser.add_argument("--budget",type=int,default=432)
    args=parser.parse_args()
    run(args.source,args.budget)
