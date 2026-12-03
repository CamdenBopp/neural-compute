"""Acquire a library from anonymous lessons and evaluate frozen retrieval after reload."""
import itertools
import json
import tempfile
from pathlib import Path

import numpy as np

from . import unknown_repair_background as bg

prior = bg.prior
GRID = np.array(list(itertools.product(np.linspace(.2,.8,16), [.035,.065,.095], np.linspace(0,1,9))))
OFFSETS = np.array(list(itertools.product([-1,0,1],repeat=3)))


def sample(rng):
    return rng.uniform([.25,.035,.05],[.75,.09,.95])


def retrieve(xy,y,shapes):
    x=bg.basis(xy)[:,:3]
    plain=bg.robust(x,y)
    if not len(shapes):
        return plain,None,0.
    f=prior.response(xy,shapes)
    beta,idx,a=bg.fit(x,f,y,'joint-plane',None)
    return (beta,shapes[idx],a) if idx>=0 else (plain,None,0.)


def discover(xy,y):
    model=retrieve(xy,y,GRID)
    for scale in (1,.5,.25,.125,.0625,.03125):
        if model[1] is None:
            break
        shapes=np.clip(model[1]+OFFSETS*np.array([.025,.02,.08])*scale,
                       [.1,.012,0],[.9,.14,1])
        model=retrieve(xy,y,shapes)
    return model


def predict(xy,model,include=True):
    beta,shape,a=model
    pred=bg.basis(xy)[:,:3]@beta
    if include and shape is not None:
        pred+=a*prior.response(xy,shape[None])[:,0]
    return pred


def lesson(rng,shape,n):
    xy=rng.integers(509,size=(n,2))/508
    beta=rng.uniform([.42,-.15,-.15],[.58,.15,.15])
    strength=rng.choice([-1,1])*rng.uniform(.035,.075)
    truth=(beta,shape,strength)
    return xy,np.rint(predict(xy,truth)*508)/508,truth


def run(seed, routing=False):
    out=Path(tempfile.mkdtemp(prefix='empty-library-',dir=prior.ROOT))
    plan=dict(seed=seed,lessons=48,plain_lessons=16,teach_fit=80,teach_validate=32,
              retain='improve total validation SSE vs robust background and vs correction removed by >4 squared reference pixels; at least two points with predicted effect >1 pixel',
              transfer='anonymous shuffled lessons, save only selected shape weights, reload; target strength and plane independent',
              tests=['recurring','novel','plain'],budgets=[12,24,48],
              primary='recurring changed-region pixel agreement at 24 observations, frozen library vs fresh discovery',
              controls=['background only','equal-size random shapes','specific matching entry removed','fresh grid and local search'],
              scoring='all target probes fit, no target acceptance gate; imperfect reuse on novel and plain cases included')
    if routing:
        plan.update(primary="24 examples, blind three-way routing vs fixed arms by full-grid agreement across equal cohorts",
                    route="fit base/library/fresh with first two thirds; select by validation SSE, then refit winning method using all probes")
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rng=np.random.default_rng(seed)
    families=[sample(rng) for _ in range(48)]
    archive=[]
    source_ids=[]
    admissions=[]
    for task in rng.permutation(64):
        xy,y,_=lesson(rng,families[task] if task<48 else None,112)
        model=discover(xy[:80],y[:80])
        plain=retrieve(xy[:80],y[:80],[])
        val=xy[80:]
        error=(predict(val,model)-y[80:])*508
        without=(predict(val,model,False)-y[80:])*508
        base_error=(predict(val,plain)-y[80:])*508
        keep=(min(without@without,base_error@base_error)-error@error>4 and
              np.sum(abs(error-without)>1)>=2)
        if keep:
            archive.append(model[1])
            source_ids.append(task)
        admissions.append(dict(task=int(task),saved=bool(keep)))
    np.savez(out/'archive.npz',shapes=np.asarray(archive).reshape(-1,3))
    (out/'admissions.json').write_text(json.dumps(admissions))
    with np.load(out/'archive.npz') as saved:
        shapes=saved['shapes']
    random=np.array([sample(rng) for _ in shapes])
    yy,xx=np.indices((137,193))
    test=np.column_stack([xx.ravel()/192,yy.ravel()/136])
    rows=[]
    for task in range(48):
        for cohort,shape in [('recurring',families[task]),('novel',sample(rng)),('plain',None)]:
            xy,y,truth=lesson(rng,shape,48)
            actual=np.rint(predict(test,truth)*192)
            changed=actual!=np.rint(predict(test,truth,False)*192)
            removed=shapes.copy()
            if task in source_ids:
                slot=source_ids.index(task)
                removed[slot]=shapes[(slot+1)%len(shapes)]
            for b in plan['budgets']:
                route=None
                if routing:
                    m=2*b//3
                    proposals=[retrieve(xy[:m],y[:m],[]),retrieve(xy[:m],y[:m],shapes),discover(xy[:m],y[:m])]
                    route=('base','frozen','fresh')[np.argmin([np.sum((predict(xy[m:b],v)-y[m:b])**2) for v in proposals])]
                for name,candidates in [('base',[]),('frozen',shapes),('removed',removed),('random',random),('fresh',None)]:
                    model=discover(xy[:b],y[:b]) if candidates is None else retrieve(xy[:b],y[:b],candidates)
                    correct=np.rint(predict(test,model)*192)==actual
                    rows.append(dict(task=task,cohort=cohort,budget=b,arm=name,full=float(correct.mean()),
                                     changed=float(correct[changed].mean()) if changed.any() else None))
                    if name==route:
                        rows.append(dict(rows[-1],arm='routed',choice=name))
    (out/'results.json').write_text(json.dumps(rows))
    print(out,len(shapes),sum(i>=48 for i in source_ids))
    return out


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--route',action='store_true')
    routing=parser.parse_args().route
    for seed in ((120533,721336,962441) if routing else (131492,751949,986201)):
        run(seed,routing)
