"""Blind reuse of persisted spatial corrections with new signed strengths and backgrounds."""
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from . import local_image_repair as repair

ROOT = repair.binding.bank.ROOT
SOURCE = ROOT / "local-image-repair-_d7alxp1"
BUDGETS = (8, 24, 64)


def response(xy, shapes):
    c,w,d = shapes.T
    projection = xy[:, :1] + (xy[:, 1:] - xy[:, :1]) * d
    return repair.tent(projection, c, w)


def choose(design, residual):
    energy = (design**2).sum(axis=0)
    amp = np.clip((residual @ design) / np.maximum(energy, 1e-15), -.1, .1)
    losses = ((design*amp-residual[:, None])**2).sum(axis=0)
    idx = int(np.argmin(losses))
    if losses[idx] >= residual@residual - 1e-14:
        return -1, 0.
    return idx, float(amp[idx])


def run(gate_study=False):
    out = Path(tempfile.mkdtemp(prefix="repair-library-",dir=ROOT))
    saved = (SOURCE/'results.json').read_bytes()
    seed = 982413
    plan = dict(seed=seed,source=SOURCE.name,sha256=hashlib.sha256(saved).hexdigest(),
                archive="only validation-selected cross-axis tents; frozen center, radius, direction",
                budgets=BUDGETS, tasks=96, cohorts=["recurring", "novel", "plain"],
                baseline="known fresh affine background; same observations and bounded amplitude fit in all arms",
                controls=["no correction","blind library","matched entry removed, duplicate substituted","random equal-sized dictionary from teacher prior","true shape"],
                primary="24 queries, exact changed-region source-column agreement, blind vs removal on recurring",
                tests=[137,193], metric="also full exact source-column agreement; rows unchanged; plain has no changed region")
    if gate_study:
        seed = 325807
        plan.update(seed=seed,gate="same 24 probes; keep selected fit only when max residual at most 1 reference pixel and base violates quantization half-bin",
                    primary="full agreement on novel and plain; changed-region cost on recurring; compare same blind fit with and without rejection")
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    accepted=[r for r in json.loads(saved) if r['expanded'] and r['family']=='cross-axis tent']
    order=np.random.default_rng(seed).permutation(len(accepted))
    ids=np.array([accepted[i]['task'] for i in order])
    library=np.array([accepted[i]['params'][2:5] for i in order])
    def draw(rng,size):
        c,w,d=rng.uniform([.25,.025,.1],[.75,.085,.9],(size,3)).T
        return np.column_stack([c,w,(d+.5)%1])
    native=draw(np.random.default_rng([seed,1]),len(library))
    height,width=plan['tests']
    yy,xx=np.indices((height,width))
    test=np.column_stack([xx.ravel()/(width-1), yy.ravel()/(height-1)])
    rows=[]
    for task in range(96):
        rng=np.random.default_rng([seed,2,task])
        d,_,c,w=np.random.default_rng([178462,task]).uniform([.1,.2,.25,.025],[.9,.8,.75,.085])
        shared=np.array([[c,w,(d+.5)%1]])
        novel=draw(rng,1)
        pos=rng.integers(509,size=(64,2))/508
        a,b=rng.uniform(-.15,.15,2)
        def base(x):
            return .5+a*(x[:,0]-.5)+b*(x[:,1]-.5)
        strength=rng.choice([-1,1])*rng.uniform(.025,.075)
        removed=library.copy()
        hit=np.flatnonzero(ids==task)
        if len(hit):
            removed[hit[0]]=library[(hit[0]+1)%len(library)]
        for cohort in plan['cohorts']:
            shape=shared if cohort=='recurring' else novel
            amplitude=0 if cohort=='plain' else strength
            y=np.rint((base(pos)+amplitude*response(pos,shape)[:,0])*508)/508-base(pos)
            base_test=np.rint(base(test)*(width-1))
            truth=np.rint((base(test)+amplitude*response(test,shape)[:,0])*(width-1))
            changed=truth!=base_test
            for arm,features in ([('base',np.zeros((1,3))),('blind',library),('removed',removed),('random',native),('true',shape)] + ([('gated',library)] if gate_study else [])):
                design=response(pos,features) if arm!='base' else np.zeros((len(pos),1))
                for budget in BUDGETS:
                    idx,amp=choose(design[:budget],y[:budget])
                    if arm=='gated' and idx>=0:
                        unexplained=np.max(np.abs(y[:budget]-design[:budget,idx]*amp))*508
                        base_error=np.max(np.abs(y[:budget]))*508
                        if unexplained>1 or base_error<=.5+1e-9:
                            idx,amp=-1,0.
                    effect=amp*response(test,features[idx:idx+1])[:,0] if idx>=0 else 0.
                    correct=np.rint((base(test)+effect)*(width-1))==truth
                    rows.append(dict(task=task,cohort=cohort,arm=arm,budget=budget,choice=idx,
                                     matched=bool(arm=='blind' and idx>=0 and ids[idx]==task),
                                     full=float(correct.mean()), changed=float(correct[changed].mean()) if changed.any() else None))
    (out/'results.json').write_text(json.dumps(rows))
    print(out,len(library))
    for cohort in plan['cohorts']:
        for arm in (('base','blind','gated') if gate_study else ('base','blind','removed','random','true')):
            sel=[r for r in rows if (r['cohort'],r['arm'],r['budget'])==(cohort,arm,24)]
            print(cohort,arm,round(np.mean([r['full'] for r in sel]),4),
                  round(np.mean([r['changed'] for r in sel]),4) if cohort!='plain' else '-',sum(r['matched'] for r in sel))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--gate-study',action='store_true')
    run(parser.parse_args().gate_study)
