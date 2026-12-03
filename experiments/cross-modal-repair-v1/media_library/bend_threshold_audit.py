"""Separate waveform prediction errors from the effect of a conservative threshold."""
from functools import lru_cache
import json
from pathlib import Path
import tempfile

import numpy as np
from . import one_check_family_shift as family

ROOT=family.ROOT
ARMS=('guard','mean','symmetric_guard','always')


@lru_cache(maxsize=1)
def owner_weights():
    with np.load(family.CHECKPOINT) as f:
        return f['trained']/f['scale']


def differences(ends,owner,action,profile,mix):
    idx=np.arange(4)[:,None]*2000+1000+np.arange(-128,128)
    t=idx/family.signal.audio.RATE
    phase=ends[:,0]*t[:,:,None]+np.diff(ends).ravel()*t[:,:,None]**2/2
    grid=family.FEATURES.study.GRID
    edit=family.FEATURES.edits(grid,profile)[action]
    integral=np.r_[0,np.cumsum((edit[:-1]+edit[1:])*np.diff(grid)/2)]
    alternative=phase.copy()
    alternative[:,:,owner]+=np.interp(t,grid,integral)
    losses=[]
    for cycles in (phase,alternative):
        angle=2*np.pi*cycles
        basis=np.concatenate([np.cos(angle),np.sin(angle)],axis=2)
        scores=[]
        for design,y in zip(basis,mix[idx],strict=True):
            pair=[]
            for train,test in [(slice(0,128),slice(128,None)),(slice(128,None),slice(0,128))]:
                amp=np.linalg.lstsq(design[train],y[train],rcond=1e-5)[0]
                pair.append(np.mean((design[test]@amp-y[test])**2))
            scores.append(pair)
        losses.append(np.array(scores))
    return losses[0]-losses[1]


def diagnose(ends,obs,truth,active,profile,mix,original):
    """Score the chosen action before gating; record forward and reverse block errors without changing the owner or waveform samples."""
    owner=int((np.asarray(original['x'])@owner_weights()).argmax())
    action=original['actions'][owner]
    delta=differences(ends,owner,action,profile,mix)
    forward=delta[:,0]
    both=delta.mean(1)
    guard=bool(forward.mean()>forward.std(ddof=1)/2)
    assert guard==original['passed'][owner]
    t=np.linspace(0,1,101)
    paths=ends[:,:1]+np.diff(ends)*t
    paths[owner]+=family.FEATURES.edits(t,profile)[action]
    cost=(abs(paths[:,None]-truth)*active).sum(2)/active.sum(1)
    assigned=cost[np.arange(4),family.signal.ORDERS]
    gains=np.array([(assigned<=tol).sum(1).max() for tol in (10,25)])-original['base']
    assert np.array_equal(gains*guard,original['gain'][owner])
    gates=dict(guard=guard,mean=bool(forward.mean()>0),
               symmetric_guard=bool(both.mean()>both.std(ddof=1)/2),always=True)
    return dict(action=action,raw=gains.tolist(),block_delta=delta.tolist(),
                decisions={k:bool(v if action>=3 else guard) for k,v in gates.items()})


def run():
    out=Path(tempfile.mkdtemp(prefix='bend-threshold-',dir=ROOT))
    pairs={'replay':(49301,49302),'fresh':(84207,84208)}
    plan=dict(seeds=pairs,primary='Among beneficial rejected bends distinguish nonpositive mean waveform improvement from positive but below threshold. Remove one-standard-error guard on bends only; compare 10 Hz selected matches with original in each family.',
              secondary='Fit reverse half too and average forward/reverse differences within each block before applying same guard. Extra fitting but identical sampled input. Always accept bends as ceiling-independent control. No parameter tuning.',
              cohorts=family.COHORTS)
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    totals={}
    by_cohort={}
    for split,seeds in pairs.items():
        archive=family.run(diagnose,seeds=seeds)
        rows=json.loads((archive/'results.json').read_text())
        totals[split]={}
        by_cohort[split]={}
        for kind in family.signal.KINDS:
            group=[r for r in rows if r['kind']==kind]
            scores={a:np.sum([np.array(r['base'])+np.array(r['raw'])*r['decisions'][a] for r in group],axis=0).tolist() for a in ARMS}
            helpful=[r for r in group if r['action']>=3 and r['raw'][0]>0]
            rejected=[r for r in helpful if not r['decisions']['guard']]
            scores.update(helpful_bends=len(helpful),rejected_for_score=sum(not r['decisions']['mean'] for r in rejected),
                          rejected_for_threshold=sum(r['decisions']['mean'] for r in rejected))
            totals[split][kind]=scores
            by_cohort[split][kind]={c:{a:sum(r['base'][0]+r['raw'][0]*r['decisions'][a] for r in group if r['cohort']==c) for a in ARMS} for c in family.COHORTS}
        (out/(split+'-archive.txt')).write_text(archive.name+'\n')
    (out/'summary.json').write_text(json.dumps(totals,indent=2))
    (out/'cohort-summary.json').write_text(json.dumps(by_cohort,indent=2))
    print(out,totals)


if __name__=='__main__':
    run()
