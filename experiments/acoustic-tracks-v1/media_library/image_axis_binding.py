"""Infer input projection and output coordinate from sparse image correspondences."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import speech_to_columns as transfer

bank = transfer.bank
SOURCE = bank.ROOT / "speech-to-columns-zpaa85g8"
SEED = 815972


def project(xy, angle):
    # Zero and one select x and y. Interior values read both coordinates.
    return xy[:, 0] + angle * (xy[:, 1] - xy[:, 0])


def choose(xy, labels, features, directions):
    best = None
    for direction in directions:
        t = project(xy, direction)
        for channel in (0, 1):
            read, error = bank.fit(features, t, labels[:, channel])
            idx = bank.select(error)
            untouched = 1-channel
            loss = error[idx] + np.mean((xy[:, untouched]-labels[:, untouched])**2)
            if best is None or loss < best[0] - 1e-16:
                best = loss, direction, channel, features[idx], read[idx]
    return best[1:]


def tune(xy, labels, params):
    direction, channel, h, _ = params
    if abs(h[0]) < 1e-12:
        return params
    def fit(values):
        t = project(xy, values[0])
        z = np.column_stack([t, np.ones(len(t)), np.maximum(t-values[1], 0)])
        read = np.linalg.lstsq(z, labels[:, channel], rcond=1e-10)[0]
        return z @ read - labels[:, channel], read
    ini = [direction, np.clip(-h[1]/h[0],0,1)]
    values = np.asarray(ini)
    for _ in range(40):
        residual, read = fit(values)
        t = project(xy, values[0])
        active = t > values[1]
        z = np.column_stack([t, np.ones(len(t)), np.maximum(t-values[1],0)])
        jac = np.column_stack([(xy[:,1]-xy[:,0])*(read[0]+active*read[2]), -read[2]*active])
        jac -= z @ np.linalg.lstsq(z,jac,rcond=1e-10)[0]
        step = np.linalg.lstsq(jac,-residual,rcond=1e-8)[0]
        for fraction in (1,.5,.25,.125,.0625):
            candidate = np.clip(values+fraction*step,0,1)
            if np.linalg.norm(fit(candidate)[0]) < np.linalg.norm(residual)*(1-1e-10):
                values = candidate
                break
        else:
            break
    d,k = values
    return d, channel, np.array([1.,-k]), fit(values)[1]


def run():
    out = Path(tempfile.mkdtemp(prefix="image-binding-",dir=bank.ROOT))
    plan = dict(seed=SEED, bank=SOURCE.name, examples=16, reference_side=509,
                cohorts=["cardinal", "interior excluding five search directions by at least .04"],
                routing="five convex x/y projections, two output channels; other coordinate copied",
                arms=["fixed horizontal", "speech search", "grid search", "speech tuned", "grid tuned", "routing supplied"],
                target="fresh output levels; shared audio bend; all 74 source tasks including missing features",
                primary="exact source-pixel agreement at unseen resolutions; search vs fixed on cardinal and tuned vs search on interior",
                tests=[[83,127],[179,103]], observations="exact integer pixel correspondences supplied directly")
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with np.load(SOURCE/'speech-features.npz') as saved:
        features=saved['hidden']
    grid=np.column_stack([np.ones(len(features)), -np.linspace(.18,.82,len(features))])
    directions=np.linspace(0,1,5)
    coords=[]
    for height,width in plan['tests']:
        yy,xx=np.indices((height,width))
        coords.append((np.column_stack([xx.ravel()/(width-1),yy.ravel()/(height-1)]),np.array([width-1,height-1])))
    rows=[]
    for i,path in enumerate(transfer.warp.speech.recordings()):
        length=len(transfer.warp.speech.signal(path))
        for j in range(2):
            original=np.random.default_rng([transfer.SEED,i,j])
            original.integers(length-bank.N+1)
            knot=original.uniform(.2,.8)
            rng=np.random.default_rng([SEED,i,j])
            channel=int(rng.integers(2))
            levels=transfer.levels(rng)
            interior=rng.uniform(.05,.95)
            while min(abs(directions-interior))<.04:
                interior=rng.uniform(.05,.95)
            xy=rng.integers(509,size=(16,2))/508
            for cohort,d in [('cardinal',float(rng.integers(2))),('interior',interior)]:
                def target(x):
                    y=x.copy()
                    y[:,channel]=np.interp(project(x,d),[0,knot,1],levels)
                    return y
                y=np.rint(target(xy)*508)/508
                speech=choose(xy,y,features,directions)
                native=choose(xy,y,grid,directions)
                h,r=transfer.predict(features,project(xy,d),y[:,channel])
                hf,rf=transfer.predict(features,xy[:,0],y[:,0])
                arms=[(0,0,hf,rf),speech,native,tune(xy,y,speech),tune(xy,y,native),(d,channel,h,r)]
                for arm,(direction,chosen,h,r) in zip(plan['arms'],arms):
                    scores=[]
                    for test,scale in coords:
                        pred=test.copy()
                        pred[:,chosen]=np.clip(bank.predict(h[None],r[None],project(test,direction))[0],0,1)
                        scores.append(np.mean(np.all(np.rint(pred*scale)==np.rint(target(test)*scale),axis=1)))
                    rows.append(dict(task=2*i+j,cohort=cohort,arm=arm,truth=d,direction=float(direction),
                                     channel=channel,predicted_channel=chosen,agreement=float(np.mean(scores))))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for cohort in ['cardinal','interior']:
        for arm in plan['arms']:
            group=[r for r in rows if (r['cohort'],r['arm'])==(cohort,arm)]
            print(cohort,arm,round(np.mean([r['agreement'] for r in group]),5),
                  round(np.median([abs(r['truth']-r['direction']) for r in group]),5),
                  sum(r['predicted_channel']==r['channel'] for r in group))


if __name__=='__main__':
    run()
