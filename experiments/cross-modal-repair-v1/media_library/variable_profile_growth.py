"""Infer component count from independent target queries over a staged growth path."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import crossed_profile_growth as m

PENALTY = .0001


def path(x,y,limit):
    estimates=[]
    symmetric=np.empty((0,6))
    for _ in range(limit):
        old=m.pred(x,symmetric) if len(symmetric) else np.zeros(len(y))
        unit=m.initial(x,y,old)
        symmetric=m.tune(x,y,np.vstack([symmetric,unit]),False)
        estimates.append(m.tune(x,y,symmetric,True))
    return estimates


def queries(predictions,budget):
    # Split the budget evenly across adjacent size comparisons, skipping repeats.
    delta=abs(np.diff(predictions,axis=0))
    ranked=np.argsort(-delta,axis=1,kind='stable')
    taken=set()
    order=[]
    for step in range(budget):
        row=ranked[step%len(ranked)]
        point=next(int(p) for p in row if p not in taken)
        order.append(point)
        taken.add(point)
    return order


def run(seed=497282,tasks=32,fit_count=192):
    out=Path(tempfile.mkdtemp(prefix='variable-ridges-',dir=m.ROOT))
    plan=dict(seed=seed,tasks_per_count=tasks,fit=fit_count,pool=512,validation=24,audit=4096,
              generator='one through four independently sampled asymmetric ridges joined by maximum',
              growth='greedily add symmetric ridge; tune symmetric backbone; release powers for each size separately',
              decisions=['first failed marginal validation gain','global validation MSE plus .0001 per component','fixed two','supplied count'],
              primary='global random-validation strict passes and count recovery by true count; matched active queries for validation',
              audit_threshold=.025)
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for count in range(1,5):
        for task in range(tasks):
            rng=np.random.default_rng([seed,count,task])
            x=rng.random((fit_count+512+4096,2))
            units=np.array([np.r_[m.library.sample(rng),rng.uniform(.45,1),rng.uniform(1,2.5,2)] for _ in range(count)])
            truth=m.pred(x,units)
            y=np.rint(truth[:fit_count+512]*255)/255
            models=path(x[:fit_count],y[:fit_count],4)
            pool=x[fit_count:fit_count+512]
            forecasts=np.array([m.pred(pool,p) for p in models])
            audit=x[fit_count+512:]
            errors=[np.abs(m.pred(audit,p)-truth[-4096:]) for p in models]
            for policy,ids in [('random',np.arange(24)),('disagreement',queries(forecasts,24))]:
                loss=np.mean((forecasts[:,ids]-y[fit_count+np.array(ids)])**2,1)
                early=next((i for i in range(3) if loss[i]-loss[i+1]<=PENALTY),3)
                settings={'early':early,'global':int(np.argmin(loss+PENALTY*np.arange(4))),
                          'fixed two':1,'supplied':count-1}
                for arm,i in settings.items():
                    err=errors[i]
                    rows.append(dict(task=task,count=count,policy=policy,arm=arm,size=i+1,
                                     passed=bool(max(err)<=.025),maximum=float(max(err)),rmse=float(np.mean(err**2)**.5),
                                     losses=loss.tolist()))
    (out/'results.json').write_text(json.dumps(rows))
    print(out,flush=True)
    for count in range(1,5):
        for policy,arm in [('random','global'),('disagreement','global'),('random','early'),('random','fixed two'),('random','supplied')]:
            g=[r for r in rows if (r['count'],r['policy'],r['arm'])==(count,policy,arm)]
            print(count,policy,arm,sum(r['size']==count for r in g),sum(r['passed'] for r in g),round(np.mean([r['rmse'] for r in g]),4))
    return out


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--seed',type=int,default=497282)
    parser.add_argument('--fit',type=int,default=192)
    args=parser.parse_args()
    run(seed=args.seed,fit_count=args.fit)
