"""Train proposal scores on fitted partial explanations with numerical feedback only."""
import argparse
import json
import tempfile
from pathlib import Path

import numpy as np

from . import learn_pair_proposals as learner

m=learner.m
REFERENCE=m.ROOT/'learned-pairs-5zzph0pt'


def grow(x,y,params,rng,budget,policy,net=None,exponent=1.):
    other=m.pred(x,params) if len(params) else np.zeros(len(x))
    pack=learner.pool(x,y,other,rng)
    if pack is None:
        shapes=m.library.GRID[rng.choice(learner.prior.N,budget,replace=False)]
    else:
        c,d,f,hw=pack
        if net is not None:
            w=learner.probabilities(f[:,:len(net['mu'])],net)
        elif policy=='heuristic':
            w=hw
        else:
            w=np.ones(len(c))
        w=w**exponent
        take=rng.choice(len(c),budget,p=w/w.sum())
        shapes=np.column_stack([c[take],rng.uniform(.025,.1,budget),d[take]])
    unit=learner.prior.propose(x,y,other,shapes)
    return m.tune(x,y,np.vstack([params,unit]),False)


def collect():
    features=[]; labels=[]
    for task in range(300):
        _,x,y=learner.scene(719468,task,384)
        params=np.empty((0,6))
        for slot in range(task%4):
            rng=np.random.default_rng([799352,task,slot])
            params=grow(x[:192],y[:192],params,rng,32,'uniform')
        other=m.pred(x,params) if len(params) else np.zeros(len(x))
        pack=learner.pool(x[:192],y[:192],other[:192],np.random.default_rng([847513,task]))
        if pack is None:
            continue
        c,d,f,_=pack
        atoms=m.library.prior.response(x[192:],np.column_stack([c,np.full(len(c),.055),d]))
        yy=y[192:];baseline=other[192:]
        mask=yy>baseline+1/510
        amp=np.clip((yy[mask]@atoms[mask])/np.maximum((atoms[mask]**2).sum(0),1e-10),.05,1.1)
        loss=((yy[:,None]-np.maximum(baseline[:,None],atoms*amp))**2).mean(0)
        features.append(f);labels.append(loss<=np.quantile(loss,.1))
    return np.vstack(features),np.concatenate(labels)


def run(source=None,seed=678219):
    out=Path(tempfile.mkdtemp(prefix='experience-pairs-',dir=m.ROOT))
    plan=dict(seed=seed,source=str((source or out).name),reference=REFERENCE.name,train_scenes=300,test_scenes=96,
              budgets=[32,432],arms=['uniform','heuristic','teacher-state','experience','without-score'],
              experience='learner grows 0..3 slots using uniform eligible pair proposals at budget 32; separate numerical observations rank next candidates',
              ablation='without-score excludes explicit log heuristic feature; engineered measurement, residual and geometry features remain',
              primary='32-proposal strict pass count, without-score vs uniform and heuristic; secondary privileged-state vs experienced-state numerical ranking',
              audit='max discrepancy <=.025 at 4096 unseen coordinates; known four-component maximum architecture')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    if source is None:
        f,y=collect()
        for name,z in [('experience',f),('without-score',f[:,:-1])]:
            np.savez(out/f'{name}.npz',**learner.train(z,y,34129))
    nets={}
    for name,path in [('teacher-state',REFERENCE/'numerical.npz'),('experience',(source or out)/'experience.npz'),
                      ('without-score',(source or out)/'without-score.npz')]:
        with np.load(path) as weights:
            nets[name]=dict(weights)
    rows=[]
    for task in range(plan['test_scenes']):
        units,x,y=learner.scene(seed,task,4288)
        truth=m.pred(x[192:],units)
        for b in plan['budgets']:
            for name in plan['arms']:
                params=np.empty((0,6))
                for slot in range(4):
                    rng=np.random.default_rng([189365,task,slot])
                    params=grow(x[:192],y[:192],params,rng,b,name,nets.get(name))
                params=m.tune(x[:192],y[:192],params,True)
                err=abs(m.pred(x[192:],params)-truth)
                rows.append(dict(task=task,budget=b,arm=name,passed=bool(err.max()<=.025),
                                 maximum=float(err.max()),rmse=float(np.mean(err**2)**.5)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for b in plan['budgets']:
        for name in plan['arms']:
            g=[r for r in rows if (r['arm'],r['budget'])==(name,b)]
            print(b,name,sum(r['passed'] for r in g),round(np.mean([r['rmse'] for r in g]),5))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path)
    parser.add_argument('--seed',type=int,default=678219)
    args=parser.parse_args()
    run(args.source,args.seed)
