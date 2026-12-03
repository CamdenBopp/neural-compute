"""Choose how two learned spatial profiles interact using held-out pixel queries."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import crossed_profile_growth as model


def run():
    seed=624183
    out=Path(tempfile.mkdtemp(prefix='profile-combiner-',dir=model.ROOT))
    plan=dict(seed=seed,tasks=64,fit=192,verification=16,pool=512,test=4096,
              teachers=['max','sum'],hypotheses=['max','sum'],
              primary='correct combiner and maximum audit error <=.025 for independent 16 random vs disagreement probes',
              control='both combiners start from same fitted two-profile maximum; both get the same joint refinement budget',
              limits='positive bounded unit profiles, sum clipped to [0,1], flexible flanks in both candidates')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(64):
        rng=np.random.default_rng([seed,task])
        x=rng.random((192+512+4096,2))
        c,r,d=model.library.sample(rng)
        truth_units=np.array([[c,r,d,1,*rng.uniform(1,2.5,2)],[c+1.6*r,r,(d+.5)%1,.6,1,1]])
        for truth in ('max','sum'):
            reference=model.pred(x,truth_units,truth)
            y=np.rint(reference[:704]*255)/255
            first=model.fit(x[:192],y[:192],2,True)
            candidates=[model.tune(x[:192],y[:192],first,True,op) for op in ('max','sum')]
            forecasts=np.array([model.pred(x[192:704],v,op) for v,op in zip(candidates,('max','sum'))])
            gap=abs(forecasts[0]-forecasts[1])
            for policy,ids in [('random',np.arange(16)),('disagreement',np.argsort(-gap,kind='stable')[:16])]:
                loss=((forecasts[:,ids]-y[192+ids])**2).mean(1)
                pick=int(np.argmin(loss))
                for arm,i in [('selected',pick),('supplied',int(truth=='sum'))]:
                    op=('max','sum')[i]
                    err=abs(model.pred(x[704:],candidates[i],op)-reference[704:])
                    rows.append(dict(task=task,truth=truth,policy=policy,arm=arm,chosen=op,
                                     max_error=float(err.max()),rmse=float(np.mean(err**2)**.5),passed=bool(err.max()<=.025)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for truth in ('max','sum'):
        for policy in ('random','disagreement'):
            for arm in ('selected','supplied'):
                g=[r for r in rows if (r['truth'],r['policy'],r['arm'])==(truth,policy,arm)]
                print(truth,policy,arm,sum(r['chosen']==truth for r in g),sum(r['passed'] for r in g),round(np.mean([r['rmse'] for r in g]),4))


if __name__=='__main__':
    run()
