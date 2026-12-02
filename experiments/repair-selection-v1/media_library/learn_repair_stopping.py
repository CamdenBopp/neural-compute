"""Offline fitted stopping decisions with held-out repair identities and new observations."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import active_repair_queries as active

BUDGETS = (4,8,16,24)
COST = .001
ROOT = active.prior.ROOT


def episodes(path):
    records = json.loads((path/'results.json').read_text())
    grouped = {}
    for r in records:
        if r['policy']=='adaptive' and r['budget'] in BUDGETS:
            grouped.setdefault((r['task'],r['cohort']),{})[r['budget']]=r
    return [[steps[n] for n in BUDGETS] for steps in grouped.values()]


def inputs(ep, stage):
    s = ep[stage]
    prev = ep[max(stage-1,0)]
    alive = s['alive']
    return [1., alive==0, alive==1, 1<alive<=4, np.log1p(alive)/5,
            s['choice']>=0, abs(s['amp'])*10, s['stop'],
            stage>0 and prev['choice']==s['choice'], abs(s['amp']-prev['amp'])*10,
            np.log1p(prev['alive']-alive)/5]


def value(ep, stage, penalty=0.):
    return ep[stage]['full'] - COST * BUDGETS[stage] - penalty*(ep[stage]['cohort']=='novel' and ep[stage]['choice']>=0)


def fit(data, penalty):
    # Work backward. Regress the realized net advantage of following the later policy.
    selected = np.full(len(data),3)
    weights = {}
    for stage in (2,1,0):
        x = np.array([inputs(ep,stage) for ep in data])
        advantage = [value(ep,k,penalty)-value(ep,stage,penalty) for ep,k in zip(data,selected)]
        weights[stage] = np.linalg.solve(x.T@x+np.eye(x.shape[1])*.5,x.T@advantage)
        selected[x@weights[stage]<=0] = stage
    return weights


def run(risk_study=False):
    out=Path(tempfile.mkdtemp(prefix="learned-stopping-",dir=ROOT))
    sources=['active-repair-hwv2pkcc','active-repair-2_jktx3n']
    seeds=[431092,271907,588302]
    penalty=.25 if risk_study else 0.
    if risk_study:
        seeds=[436159,903124,542158]
    folds=np.array_split(np.random.default_rng(733).permutation(96),4)
    plan=dict(train=sources,test_seeds=seeds,folds=[f.tolist() for f in folds],
              reward="exact full-grid agreement minus .001 per pixel query; equal weights across cohorts",
              primary="mean reward learned vs best fixed budget selected on each training fold",
              controller="ridge penalty .5, backward regression, decisions at 4/8/16/24, no cohort, identity or evaluation metrics in features",
              comparison="paired fixed budgets, previous singleton rule, hindsight best budget; same adaptive query trajectory")
    plan["novel_acceptance_penalty"]=penalty
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    train=sum((episodes(ROOT/name) for name in sources),[])
    tests=[active.run(seed=seed) for seed in seeds]
    rows=[]
    checkpoints={}
    for i,fold in enumerate(folds):
        data=[ep for ep in train if ep[0]['task'] not in fold]
        weights=fit(data,penalty)
        original=fit(data,0.) if risk_study else weights
        fixed=int(np.argmax([np.mean([value(ep,k,penalty) for ep in data]) for k in range(4)]))
        checkpoints[i]=dict(weights={k:v.tolist() for k,v in weights.items()},fixed=BUDGETS[fixed])
        for path in tests:
            raw=json.loads((path/'results.json').read_text())
            stops={(r['task'],r['cohort']):r for r in raw if r['budget']=='stop' and r['policy']=='adaptive'}
            for ep in episodes(path):
                task,cohort=ep[0]['task'],ep[0]['cohort']
                if task not in fold:
                    continue
                k=next((j for j in range(3) if np.dot(inputs(ep,j),weights[j])<=0),3)
                methods={'learned':ep[k], 'train-fixed':ep[fixed], 'singleton':stops[task,cohort],
                         'hindsight':ep[np.argmax([value(ep,j,penalty) for j in range(4)])]}
                if risk_study:
                    old=next((j for j in range(3) if np.dot(inputs(ep,j),original[j])<=0),3)
                    methods["original"]=ep[old]
                methods.update({str(n):r for n,r in zip(BUDGETS,ep)})
                for method,r in methods.items():
                    rows.append(dict(task=task,cohort=cohort,trace=path.name,method=method,n=r['n'],
                                     full=r['full'],changed=r['changed'],accepted=r['choice']>=0,
                                     utility=r['full']-COST*r['n']-penalty*(cohort=='novel' and r['choice']>=0)))
    (out/'controllers.json').write_text(json.dumps(checkpoints))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for method in methods:
        g=[r for r in rows if r['method']==method]
        print(method,len(g),[round(np.mean([r[key] for r in g]),5) for key in ('utility','full','n')],
              sum(r['accepted'] for r in g if r['cohort']=='novel'))
    for cohort in ('recurring','novel','plain'):
        for method in ('learned','train-fixed'):
            g=[r for r in rows if r['method']==method and r['cohort']==cohort]
            print(cohort,method, np.mean([r['n'] for r in g]),np.mean([r['full'] for r in g]))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--risk-study",action="store_true")
    run(parser.parse_args().risk_study)
