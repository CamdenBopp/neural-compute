"""Calibrate concentration on development scenes and lock it before scoring a new cohort."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import experience_pair_training as experience

m=experience.m


def evaluate(task,seed,policy,net,power):
    units,x,y=experience.learner.scene(seed,task,4288)
    params=np.empty((0,6))
    for slot in range(4):
        rng=np.random.default_rng([189365,task,slot])
        params=experience.grow(x[:192],y[:192],params,rng,32,policy,net,power)
    params=m.tune(x[:192],y[:192],params,True)
    error=abs(m.pred(x[192:],params)-m.pred(x[192:],units))
    return dict(task=task,policy=policy,power=power,passed=bool(error.max()<=.025),
                maximum=float(error.max()),rmse=float(np.mean(error**2)**.5))


def run():
    out=Path(tempfile.mkdtemp(prefix='sampling-power-',dir=m.ROOT))
    source=m.ROOT/'experience-pairs-t5vu832c'/'without-score.npz'
    plan=dict(source=str(source.relative_to(m.ROOT)),development_seed=187437,test_seed=845219,
              development_tasks=48,test_tasks=96,budget=32,powers=[.5,1.,2.,4.],
              rule='choose power independently for each policy by most strict passes then lowest mean RMSE on development; test with fixed choice and default',
              primary='performance of calibrated without-score model vs equally calibrated heuristic, known four-ridge generator')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with np.load(source) as checkpoint:
        net=dict(checkpoint)
    arms={'without-score':net,'heuristic':None}
    selected={}
    dev=[]
    for name,weights in arms.items():
        for p in plan['powers']:
            dev.extend(evaluate(i,plan['development_seed'],name,weights,p) for i in range(48))
        def rank(p):
            rows=[r for r in dev if r['policy']==name and r['power']==p]
            return (-sum(r['passed'] for r in rows),np.mean([r['rmse'] for r in rows]))
        selected[name]=min(plan['powers'],key=rank)
    (out/'selected.json').write_text(json.dumps(selected))
    (out/'development.json').write_text(json.dumps(dev))
    print(out,selected,flush=True)
    results=[]
    for name,weights in arms.items():
        for p in sorted({1.,selected[name]}):
            rows=[evaluate(i,plan['test_seed'],name,weights,p) for i in range(96)]
            print(name,p,sum(r['passed'] for r in rows),round(np.mean([r['rmse'] for r in rows]),5),flush=True)
            results.extend(rows)
    (out/'results.json').write_text(json.dumps(results))


if __name__=='__main__':
    run()
