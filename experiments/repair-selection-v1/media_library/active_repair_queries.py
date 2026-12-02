"""Sequential evidence collection for reuse of archived image repairs."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import repair_library_transfer as prior

BUDGETS = (4, 8, 16, 24)
SEED = 286943


def update(x, y, lo, hi):
    nz = x > 1e-12
    tol = 1/508
    lo[nz] = np.maximum(lo[nz], (y-tol)/x[nz])
    hi[nz] = np.minimum(hi[nz], (y+tol)/x[nz])
    hi[~nz & (abs(y)>tol)] = -1


def rollout(design, observations, policy):
    low = np.full(design.shape[1], -.1)
    high = np.full(design.shape[1], .1)
    used = np.zeros(len(design), bool)
    seen = []
    snapshots = []
    confirm_from = None
    for step in range(24):
        alive = low <= high
        if step < 4 or policy=='random' or (policy=='random-confirm' and confirm_from is not None) or not alive.any():
            idx = np.flatnonzero(~used)[0]
        else:
            x = design[:,alive]
            # Uniform mixture of the endpoints of each feasible amplitude interval.
            mean = x @ ((low[alive]+high[alive])/2) / x.shape[1]
            second = (x*x) @ ((low[alive]**2+high[alive]**2)/2) / x.shape[1]
            idx = np.argmax(np.where(used,-np.inf,second-mean**2))
        seen.append(int(idx))
        used[idx] = True
        update(design[idx],observations[idx],low,high)
        alive = low<=high
        z = design[seen]
        y = observations[seen]
        ids = np.flatnonzero(alive)
        agent = -1
        amplitude = 0.
        base_ok = abs(y).max()<=.5/508+1e-12
        if len(ids) and not base_ok:
            x = z[:,ids]
            amps = np.clip((y@x)/np.maximum((x*x).sum(0),1e-15),low[ids],high[ids])
            best = np.argmin(((y[:,None]-x*amps)**2).sum(0))
            agent, amplitude = int(ids[best]),float(amps[best])
        snapshots.append(dict(probes=seen.copy(),alive=len(ids),choice=agent,amp=amplitude,
                              stop=bool(not len(ids) or (len(ids)==1 and not base_ok and
                                  (high[ids[0]]-low[ids[0]])*192<=1))))
        if step >= 3 and confirm_from is None and snapshots[-1]["stop"]:
            confirm_from = step
    return snapshots


def run(confirm=False, seed=None):
    out = Path(tempfile.mkdtemp(prefix='active-repair-',dir=prior.ROOT))
    plan = dict(seed=SEED,source=prior.SOURCE.name, tasks=96,cohorts=['recurring','novel','plain'],
                budgets=BUDGETS, initial=4,pool=512, amplitude_bounds=[-.1,.1],tolerance='one pixel at width 509',
                policy='maximize variance across feasible hypothesis endpoints, random fallback if empty',
                stopping='earliest at or after 4: empty library or singleton, base contradicted, amplitude span <=1 pixel at width 193; maximum 24',
                primary='changed-region agreement after 16 adaptive vs 16 random probes in recurring cohort',
                secondary='full-grid accuracy, acceptance and queries consumed by stopping rule')
    if confirm:
        plan.update(seed=749182,followup="fresh seed. After a provisional singleton stop, query four more pixels adaptively or uniformly; empty set stops immediately, cap 24. Apply same decision rule at end.")
    if seed is not None:
        plan['seed'] = seed
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    source=json.loads((prior.SOURCE/'results.json').read_text())
    saved=[r for r in source if r['expanded'] and r['family']=='cross-axis tent']
    library=np.array([r['params'][2:5] for r in saved])
    yy,xx=np.indices((137,193))
    test=np.column_stack([xx.ravel()/192,yy.ravel()/136])
    test_response=prior.response(test,library)
    rows=[]
    for task in range(96):
        rng=np.random.default_rng([plan['seed'],task])
        raw=rng.choice(509**2,512,replace=False)
        pool=np.column_stack([raw%509,raw//509])/508
        design=prior.response(pool,library)
        gradient=rng.uniform(-.15,.15,2)
        base=.5+(pool-.5)@gradient
        background=.5+(test-.5)@gradient
        amp=rng.choice([-1,1])*rng.uniform(.025,.075)
        d,_,c,w=np.random.default_rng([178462,task]).uniform([.1,.2,.25,.025],[.9,.8,.75,.085])
        novel=rng.uniform([.25,.025,.1],[.75,.085,.9])
        novel[2]=(novel[2]+.5)%1
        for cohort in plan['cohorts']:
            shape=np.array([[c,w,(d+.5)%1]]) if cohort=='recurring' else novel[None]
            strength=0 if cohort=='plain' else amp
            obs=np.rint((base+strength*prior.response(pool,shape)[:,0])*508)/508-base
            truth=np.rint((background+strength*prior.response(test,shape)[:,0])*192)
            changed=truth!=np.rint(background*192)
            for policy in (('adaptive','active-confirm','random-confirm') if confirm else ('random','adaptive')):
                trace=rollout(design,obs,policy)
                stopping=next((i+1 for i,s in enumerate(trace) if i>=3 and s['stop']),24)
                if policy.endswith('confirm') and trace[stopping-1]['alive']:
                    end=min(24,stopping+4)
                    stopping=next((k for k in range(stopping+1,end+1) if trace[k-1]['alive']==0),end)
                for budget in (*BUDGETS,'stop'):
                    n=stopping if budget=='stop' else budget
                    state=trace[n-1]
                    effect=test_response[:,state['choice']]*state['amp'] if state['choice']>=0 else 0.
                    correct=np.rint((background+effect)*192)==truth
                    rows.append(dict(task=task,cohort=cohort,policy=policy,budget=budget,n=n,**state,
                                     full=float(correct.mean()),changed=float(correct[changed].mean()) if changed.any() else None))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for cohort in plan['cohorts']:
        for budget in (16,24,'stop'):
            for policy in (('adaptive','active-confirm','random-confirm') if confirm else ('random','adaptive')):
                group=[s for s in rows if (s['cohort'],s['budget'],s['policy'])==(cohort,budget,policy)]
                print(cohort,budget,policy,*[round(np.mean([s[k] for s in group]),4) for k in ('n','full')],
                      round(np.mean([s['changed'] for s in group]),4) if cohort!='plain' else '-',
                      sum(s['choice']>=0 for s in group))

    return out


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--confirm",action="store_true")
    run(parser.parse_args().confirm)
