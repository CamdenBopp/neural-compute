"""Compare physical response scoring during growth and final polishing of track fits."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import window_track_fit as fit

audio=fit.audio


def grow(x,y,p,rng,policy,net):
    base=fit.predict(x,p,'rss') if len(p) else np.zeros(len(x))
    pack=audio.exp.learner.pool(x,y,base,rng)
    if policy=='uniform slopes' or pack is None:
        # Broad descending-track interval, covering the generator without exact bounds.
        start=rng.uniform(.15,1.,32)
        end=start-rng.uniform(0,.8,32)
    else:
        c,d,features,hw=pack
        w=audio.exp.learner.probabilities(features[:,:9],net)**4 if policy=='visual ranking' else hw
        idx=rng.choice(len(w),32,p=w/w.sum())
        d=np.maximum(d[idx],1e-6)
        start=c[idx]/d
        end=(c[idx]-1+d)/d
    candidates=np.clip(np.column_stack([start,end,np.ones(32)]),[-.2,-.2,.001],[1.2,1.2,1.5])
    return fit_candidates(x,y,p,base,candidates)


def fit_candidates(x,y,p,base,candidates):
    fields=fit.fields(x,candidates)
    residual=np.sqrt(np.maximum(0,y*y-base*base))
    candidates[:,2]=np.clip((residual@fields)/np.maximum((fields**2).sum(0),1e-12),.001,1.5)
    pred=np.sqrt(base[:,None]**2+(fields*candidates[:,2])**2)
    best=candidates[np.argmin(((y[:,None]-pred)**2).mean(0))]
    return fit.tune(x,y,np.vstack([p,best]),'rss')


def run():
    out=Path(tempfile.mkdtemp(prefix='window-search-',dir=audio.m.ROOT))
    plan=dict(seed=543690,tasks=64,observations=192,proposals_per_slot=32,
              primary='recovered tracks using physical-response search vs late physical refit, same frozen neural ranking',
              arms=['late-window','visual ranking','heuristic ranking','uniform slopes'],
              qualification='direct search fits endpoint and amplitude at each growth stage, eliminating the image width parameter and its random draw; proposal sequences are not identical')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with np.load(audio.m.ROOT/'experience-pairs-t5vu832c'/'without-score.npz') as f:
        net=dict(f)
    rows=[]
    for task in range(64):
        rng=np.random.default_rng([plan['seed'],task])
        start=audio.LOW+audio.BAND*rng.uniform(.4,.94,4)
        end=start-audio.BAND*rng.uniform(.06,.38,4)
        _,xy,spec=audio.capture(start,end,rng.uniform(.45,1,4),rng.uniform(0,2*np.pi,4))
        ids=rng.choice(len(xy),192,replace=False)
        x=xy[ids];y=np.rint(spec[ids]*255)/255
        for policy in plan['arms']:
            late=policy=='late-window'
            params=np.empty((0,6 if late else 3))
            for slot in range(4):
                srng=np.random.default_rng([91852,task,slot])
                if late:
                    params=audio.exp.grow(x,y,params,srng,32,'frozen visual',net,4)
                else:
                    params=grow(x,y,params,srng,policy,net)
            if late:
                params=fit.from_visual(audio.m.tune(x,y,params,True))
            params=fit.tune(x,y,params,'rss')
            pitch=fit.errors(params,start,end)
            rows.append(dict(task=task,arm=policy,recovered=int(sum(pitch<=25)),mae=float(pitch.mean()),
                             params=params.tolist()))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for arm in plan['arms']:
        g=[r for r in rows if r['arm']==arm]
        print(arm,sum(r['recovered'] for r in g),sum(r['recovered']==4 for r in g),round(np.median([r['mae'] for r in g]),2))


if __name__=='__main__':
    run()
