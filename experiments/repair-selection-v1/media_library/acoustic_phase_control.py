"""Control phase interference and sparse evidence when reusing a visual proposal rule."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import acoustic_profile_transfer as audio


def run():
    out=Path(tempfile.mkdtemp(prefix='acoustic-phase-',dir=audio.m.ROOT))
    plan=dict(seed=713456,tasks=48,counts=[192,576],policies=['heuristic','frozen visual'],
              inputs=['one mixture','eight mixture RMS','isolated-source RMS'],
              primary='same 192 coordinates and same joints, how many track MAEs <=25 Hz for phase averaging vs single mix',
              caveat='averaging requires eight captures; isolated-source RMS uses otherwise hidden clean sources as a diagnostic')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with np.load(audio.m.ROOT/'experience-pairs-t5vu832c'/'without-score.npz') as f:
        net=dict(f)
    rows=[]
    for task in range(48):
        rng=np.random.default_rng([plan['seed'],task])
        start=audio.LOW+audio.BAND*rng.uniform(.4,.94,4)
        end=start-audio.BAND*rng.uniform(.06,.38,4)
        amps=rng.uniform(.45,1,4)
        phases=rng.uniform(0,2*np.pi,(8,4))
        mixes=[]
        for ph in phases:
            _,x,mag=audio.capture(start,end,amps,ph,False)
            mixes.append(mag)
        isolated=[audio.capture(start[i:i+1],end[i:i+1],amps[i:i+1],phases[0,i:i+1],False)[2] for i in range(4)]
        targets=[mixes[0],np.sqrt(np.mean(np.square(mixes),axis=0)),np.sqrt(np.sum(np.square(isolated),axis=0))]
        ids=rng.choice(len(x),576,replace=False)
        for cohort,target in zip(plan['inputs'],targets):
            target=target/target.max()
            for n in plan['counts']:
                pts=x[ids[:n]];y=np.rint(target[ids[:n]]*255)/255
                for policy in plan['policies']:
                    learned=policy=='frozen visual'
                    params=np.empty((0,6))
                    for slot in range(4):
                        srng=np.random.default_rng([91852,task,slot])
                        params=audio.exp.grow(pts,y,params,srng,32,policy,net if learned else None,4 if learned else 1)
                    params=audio.m.tune(pts,y,params,True)
                    errors=audio.pitch_errors(params,start,end)
                    rows.append(dict(task=task,n=n,input=cohort,policy=policy,recovered=int(sum(errors<=25)),
                                     mae=float(errors.mean())))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for n in plan['counts']:
        for cohort in plan['inputs']:
            print(n,cohort,[sum(r['recovered'] for r in rows if (r['n'],r['input'],r['policy'])==(n,cohort,p)) for p in plan['policies']])


if __name__=='__main__':
    run()
