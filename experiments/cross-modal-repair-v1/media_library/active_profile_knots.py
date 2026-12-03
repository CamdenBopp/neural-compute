"""Allocate a second-stage probe budget along the known diagonal of a convex projection."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import free_knot_profiles as profiles


def request(v,y):
    ids=np.argsort(v)
    v,y=v[ids],y[ids]
    gap=np.diff(v)
    slope=np.diff(y)/np.maximum(gap,1e-12)
    turn=abs(np.diff(slope))
    bend=np.maximum(np.r_[0.,turn],np.r_[turn,0.])
    priority=gap*(.5+np.minimum(bend,100))
    pick=np.argsort(priority)[-8:]
    return (v[pick]+v[pick+1])/2


def run():
    seed=504132
    out=Path(tempfile.mkdtemp(prefix='active-profile-',dir=profiles.ROOT))
    plan=dict(seed=seed,tasks=64,initial=96,additional=96,batch=8,test=4096,
              arms=['scatter','uniform-diagonal','bend-diagonal'],
              primary='double peak, fixed 192 total labels; audit success maximum error <=.025',
              controls='all freeze same direction from 96 random examples; uniform vs selected diagonal points isolate location policy; affine convex projection equals t at (t,t)')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(64):
        rng=np.random.default_rng([seed,task])
        scout=rng.random((96,2))
        random=rng.random((96,2))
        diagonal=(rng.permutation(96)+rng.random(96))/96
        test=rng.random((4096,2))
        c,r,d=profiles.prior.forms.structured.study.src.sample(rng)
        p,q=rng.uniform(1,2.5,2)
        for cohort in ('off-grid','double peak','crossed peaks'):
            def truth(x):
                t=(profiles.project(x,d)-c)/r
                base=np.maximum(0,1-abs(t))**np.where(t<0,p,q)
                if cohort=='off-grid':
                    return base
                v=(profiles.project(x,(d+.5)%1)-c)/r if cohort=='crossed peaks' else t
                return np.maximum(base,.6*np.maximum(0,1-abs(v-1.6)))
            def observe(x):
                return np.rint(255*truth(x))/255
            y0=observe(scout)
            angle=profiles.direction(scout,y0)
            for arm in plan['arms']:
                v=profiles.project(scout,angle)
                y=y0.copy()
                for start in range(0,96,8):
                    u=diagonal[start:start+8] if arm=='uniform-diagonal' else request(v,y)
                    x=random[start:start+8] if arm=='scatter' else np.column_stack([u,u])
                    v=np.r_[v,profiles.project(x,angle)]
                    y=np.r_[y,observe(x)]
                k,h=profiles.knots(v,y)
                err=abs(np.interp(profiles.project(test,angle),k,h)-truth(test))
                rows.append(dict(task=task,cohort=cohort,arm=arm,direction=angle,maximum=float(err.max()),
                                 good=bool(err.max()<=.025),rmse=float(np.mean(err**2)**.5)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for cohort in ('off-grid','double peak','crossed peaks'):
        for arm in plan['arms']:
            g=[s for s in rows if (s['cohort'],s['arm'])==(cohort,arm)]
            print(cohort,arm,round(np.mean([s['maximum'] for s in g]),4),sum(s['good'] for s in g))


if __name__=='__main__':
    run()
