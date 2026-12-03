"""Test staged component fitting with independent geometry and hidden combiner."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import staged_profile_fit as staged

m=staged.m


def run():
    out=Path(tempfile.mkdtemp(prefix='independent-ridges-',dir=m.ROOT))
    plan=dict(seed=316429,tasks=72,fit=192,verification=16,pool=512,audit=4096,
              geometry='two independently drawn centers, radii, directions, heights and both flank powers',
              primary='paired strict passes for staged vs direct with unknown operator selected by 16 disagreement probes',
              secondary='supplied-operator control; mean errors and overlap measured only after fitting',
              op=['max','sum'],threshold=.025)
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(72):
        rng=np.random.default_rng([plan['seed'],task])
        x=rng.random((4800,2))
        units=np.array([np.r_[m.library.sample(rng),rng.uniform(.5,1),rng.uniform(1,2.5,2)] for _ in range(2)])
        targets={op:m.pred(x,units,op) for op in plan['op']}
        distinguish=float(np.mean(abs(targets['max'][704:]-targets['sum'][704:])>.025))
        for truth in plan['op']:
            y=np.rint(targets[truth][:704]*255)/255
            for arm in ('direct','staged'):
                fits=[staged.proposal(x[:192],y[:192],op,arm=='direct') for op in plan['op']]
                predictions=np.array([m.pred(x[192:704],w,op) for w,op in zip(fits,plan['op'])])
                ids=np.argsort(-abs(predictions[0]-predictions[1]),kind='stable')[:16]
                choice=np.argmin(np.mean((predictions[:,ids]-y[192+ids])**2,axis=1))
                for route,idx in [('selected',choice),('supplied',plan['op'].index(truth))]:
                    selected=plan['op'][idx]
                    err=abs(m.pred(x[704:],fits[idx],selected)-targets[truth][704:])
                    rows.append(dict(task=task,truth=truth,arm=arm,route=route,choice=selected,
                                     overlap=distinguish,maximum=float(err.max()),passed=bool(err.max()<=.025),
                                     rmse=float(np.mean(err**2)**.5)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for arm in ('direct','staged'):
        for route in ('selected','supplied'):
            g=[r for r in rows if (r['arm'],r['route'])==(arm,route)]
            print(arm,route,sum(r['passed'] for r in g),sum(r['choice']==r['truth'] for r in g),
                  round(np.mean([r['rmse'] for r in g]),5))


if __name__=='__main__':
    run()
