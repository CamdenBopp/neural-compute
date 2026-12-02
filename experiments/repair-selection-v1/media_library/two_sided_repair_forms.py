"""Select two flank exponents and recover a signed spatial coordinate from examples."""
import itertools
import json
import tempfile
from pathlib import Path

import numpy as np

from . import anonymous_repair_forms as forms


def train(x,y,p,q,start):
    keep=y>0
    if keep.sum()<6:
        return None
    z=np.column_stack([x[keep],np.ones(keep.sum())])
    w=start.copy()
    # Teachers draw positive coordinate slopes. Visibility of the peak is inferred.
    if w[0]+w[1]<0:
        w=-w
    left=-(1-y[keep]**(1/p))
    right=1-y[keep]**(1/q)
    for _ in range(8):
        before=z@w<0
        w=np.linalg.lstsq(z,np.where(before,left,right),rcond=None)[0]
        if np.array_equal(before,z@w<0):
            break
    return w


def predict(x,w,p,q):
    if w is None:
        return np.zeros(len(x))
    t=x@w[:2]+w[2]
    return np.maximum(0,1-abs(t))**np.where(t<0,p,q)


def run():
    out=Path(tempfile.mkdtemp(prefix='two-sided-forms-',dir=forms.ROOT))
    powers=[1.,1.5,2.,2.5]
    plan=dict(seed=418147,powers=powers,tasks=72,fit=192,selection=32,gate=32,audit=2048,
              inputs='8-bit normalized output, positive coordinate slopes, unit height',
              primary='nonidentical in-menu flank exponents, independently selected vs constrained equal powers, audited accepted count',
              cohorts=['equal','mixed','off-grid','double peak'],gate_rule='same as anonymous forms study')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(72):
        rng=np.random.default_rng([plan['seed'],task])
        x=rng.random((2304,2))
        c,r,d=forms.structured.study.src.sample(rng)
        t=((1-d)*x[:,0]+d*x[:,1]-c)/r
        p,q=rng.choice(powers,2,replace=False)
        for cohort in plan['cohorts']:
            a,b=(p,p) if cohort=='equal' else (p,q)
            if cohort=='off-grid':
                a,b=rng.uniform(1,2.5,2)
            truth=np.maximum(0,1-abs(t))**np.where(t<0,a,b)
            if cohort=='double peak':
                truth=np.maximum(truth,.6*np.maximum(0,1-abs(t-1.6)))
            y=np.rint(truth*255)/255
            start=forms.fit(x[:192],y[:192],'linear')
            candidates=[]
            for u,v in itertools.product(powers,repeat=2):
                w=train(x[:192],y[:192],u,v,start)
                loss=np.mean((predict(x[192:224],w,u,v)-y[192:224])**2)
                candidates.append((loss,u,v,w))
            for arm in ['shared','separate']:
                _,u,v,w=min((c for c in candidates if arm=='separate' or c[1]==c[2]),key=lambda c:c[0])
                verify=abs(predict(x[224:256],w,u,v)-y[224:256])
                audit=abs(predict(x[256:],w,u,v)-truth[256:])
                rows.append(dict(task=task,cohort=cohort,arm=arm,true=[a,b],choice=[u,v],
                                 accepted=bool(np.count_nonzero(y[224:256])>=3 and max(verify)<=.025),
                                 good=bool(max(audit)<=.025),max_error=float(max(audit))))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for cohort in plan['cohorts']:
        for arm in ['shared','separate']:
            g=[s for s in rows if (s['cohort'],s['arm'])==(cohort,arm)]
            print(cohort,arm,sum(s['true']==s['choice'] for s in g),sum(s['accepted'] for s in g),sum(s['accepted'] and s['good'] for s in g))


if __name__=='__main__':
    run()
