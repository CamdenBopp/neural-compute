"""Select and verify a local activation on unnamed numerical demonstrations."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import structured_repair_student as structured

ROOT = structured.study.ROOT
FORMS = ('linear','square','cosine')


def render(t, form):
    if form=='cosine':
        return .5-.5*np.cos(np.pi*t)
    if form=='linear':
        return t
    if form=='square':
        return t*t
    return t**float(form)


def fit(x,y,form):
    if form=='cosine':
        unwrapped=np.arccos(1-2*y)/np.pi
    else:
        p={'linear':1.,'square':2.}.get(form,form)
        unwrapped=y**(1/float(p))
    w=structured.train(x,unwrapped[:,None])[0]
    return w


def predict(x,w,form):
    return render(structured.outputs(x,w[None])[:,0],form)


def choose(x,y,v,z,forms):
    best=None
    for form in forms:
        w=fit(x,y,form)
        errors=abs(predict(v,w,form)-z)
        loss=np.mean(errors**2)
        if best is None or loss<best[0]:
            best=loss,form,w
    return best[1:]


def run(extended=False):
    seed=368941 if extended else 572169
    out=Path(tempfile.mkdtemp(prefix='anonymous-forms-',dir=ROOT))
    plan=dict(seed=seed,tasks=60,fit=[64,192],selection=32,independent_gate=32,test=2048,
              forms=FORMS,teachers=['linear','square','cosine','continuous power','asymmetric'],
              measurements=['float','8-bit'],primary='correct family and validated installations, 192 quantized fitting labels',
              gate='at least three positive verification outputs, maximum verification error <=.025; audit test max error <=.025',
              extended=extended,controls='fixed linear, menu selected by separate validation; paired budgets and same geometry per family')
    if extended:
        plan['additional_arm']='fixed menu plus exponents .7 to 2.8 by .1, same selection and independent gate'
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for task in range(60):
        rng=np.random.default_rng([seed,task])
        shape=structured.study.src.sample(rng)
        c,r,d=shape
        power=rng.uniform(.75,2.75)
        x=rng.random((192+32+32+2048,2))
        t=((1-d)*x[:,0]+d*x[:,1]-c)/r
        base=np.maximum(1-abs(t),0)
        for teacher in plan['teachers']:
            if teacher=='asymmetric':
                truth=np.where(t<0,base,base**2.5)
            else:
                truth=render(base,power if teacher=='continuous power' else teacher)
            for quant in plan['measurements']:
                labels=np.rint(truth*255)/255 if quant=='8-bit' else truth
                for n in plan['fit']:
                    for arm,forms in [('fixed',('linear',)),('menu',FORMS)]+([('expanded',(*FORMS,*np.round(np.arange(.7,2.81,.1),2))) ] if extended else []):
                        form,w=choose(x[:n],labels[:n],x[192:224],labels[192:224],forms)
                        err=abs(predict(x[224:256],w,form)-labels[224:256])
                        audit=abs(predict(x[256:],w,form)-truth[256:])
                        accepted=bool(np.count_nonzero(labels[224:256])>=3 and max(err)<=.025)
                        rows.append(dict(task=task,teacher=teacher,quant=quant,n=n,arm=arm,
                                         selected=form,power=power,accepted=accepted,good=bool(max(audit)<=.025),
                                         max_error=float(max(audit)),rmse=float(np.mean(audit**2)**.5)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for arm in ('menu','expanded') if extended else ('menu',):
        for teacher in plan['teachers']:
            g=[s for s in rows if (s['arm'],s['teacher'],s['quant'],s['n'])==(arm,teacher,'8-bit',192)]
            print(arm,teacher,sum(s['selected']==teacher for s in g),sum(s['accepted'] for s in g),
                  sum(s['accepted'] and s['good'] for s in g),sum(s['good'] for s in g))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--expanded',action='store_true')
    run(parser.parse_args().expanded)
