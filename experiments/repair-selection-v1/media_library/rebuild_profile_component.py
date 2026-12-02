"""Matched evidence and component replacement ablations on four-ridge models."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import variable_profile_growth as growth

m=growth.m


def replace(x,y,params):
    # Try replacing each learned slot once. Select by observed training loss.
    options=[params]
    for slot in range(len(params)):
        rest=np.delete(params,slot,axis=0)
        unit=m.initial(x,y,m.pred(x,rest))
        init=np.vstack([rest,unit])
        # Hold existing exponent values through a geometry-only optimization.
        located=m.tune(x,y,init,False)
        options.append(m.tune(x,y,located,True))
    losses=[np.mean((m.pred(x,p)-y)**2) for p in options]
    idx=int(np.argmin(losses))
    return options[idx],idx


def run():
    out=Path(tempfile.mkdtemp(prefix='ridge-rebuild-',dir=m.ROOT))
    plan=dict(seed=137924,tasks=32,count=4,budgets=[192,384],audit=4096,
              primary='strict passes on nested 192/384 samples; greedy stage vs four leave-one-component-out rebuild proposals at each budget',
              diagnostic='refine from known true parameters, for separating local search failures from sample and quantization effects',
              threshold=.025)
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(plan['tasks']):
        rng=np.random.default_rng([plan['seed'],task])
        units=np.array([np.r_[m.library.sample(rng),rng.uniform(.45,1),rng.uniform(1,2.5,2)] for _ in range(4)])
        xy=rng.random((4480,2))
        truth=m.pred(xy,units)
        labels=np.rint(truth[:384]*255)/255
        for n in plan['budgets']:
            x,y=xy[:n],labels[:n]
            initial=growth.path(x,y,4)[-1]
            revised,choice=replace(x,y,initial)
            oracle=m.tune(x,y,units,True)
            for arm,params in [('greedy',initial),('rebuild',revised),('teacher-start',oracle)]:
                err=abs(m.pred(xy[384:],params)-truth[384:])
                rows.append(dict(task=task,n=n,arm=arm,passed=bool(max(err)<=.025),
                                 maximum=float(max(err)),rmse=float(np.mean(err**2)**.5),
                                 replacement=choice-1 if arm=='rebuild' else None))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for n in plan['budgets']:
        for arm in ('greedy','rebuild','teacher-start'):
            g=[r for r in rows if (r['n'],r['arm'])==(n,arm)]
            print(n,arm,sum(r['passed'] for r in g),round(np.mean([r['rmse'] for r in g]),5))


if __name__=='__main__':
    run()
