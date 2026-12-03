"""Select one track before observing any candidate waveform score."""
from functools import lru_cache
import json
from pathlib import Path
import tempfile

import numpy as np

from . import phase_proposal_controls as prior

ROOT=prior.ROOT


@lru_cache(maxsize=1)
def classifier():
    with np.load(ROOT/'factorial-routing-tkhgdgli/weights.npz') as archive:
        return tuple(archive['visual'+str(i)] for i in range(4))


def compare(ends,obs,visual,truth,profile,mix,active_times=None):
    mean,scale,w,bias=classifier()
    z=np.column_stack((obs/16,(obs/16)**2))
    scores=(z-mean)/scale@w+bias
    assert np.array_equal(scores.argmax(1),visual)
    actions=1+scores[:,1:].argmax(1)
    owners=np.arange(4)
    confidence=scores[owners,actions]-scores[:,0]
    E=prior.prior.edits(prior.prior.TIMES,profile)
    mse=((obs[:,None]-E)**2).mean(2)
    features=np.column_stack((confidence,mse[:,0]-mse[owners,actions],obs.std(1),abs(obs).mean(1),
                              scores, np.min(mse,axis=1)))
    passed=prior.experiment.waveform_features(ends,actions,profile,mix)[:,-1]>0
    t=np.linspace(0,1,101)
    paths=ends[:,:1]+np.diff(ends)*t
    dense=prior.prior.edits(t,profile)
    def counts(paths):
        if active_times is None:
            return np.array([prior.study.match(paths,truth,tol).sum() for tol in (10,25)])
        cost=(abs(paths[:,None]-truth)*active_times).sum(2)/active_times.sum(1)
        assigned=cost[np.arange(4),prior.study.ORDERS]
        return np.array([(assigned<=tol).sum(1).max() for tol in (10,25)])
    unchanged=counts(paths)
    gains=[]
    for j in owners:
        candidate=paths.copy()
        if passed[j]:
            candidate[j]+=dense[actions[j]]
        gains.append((counts(candidate)-unchanged).tolist())
    return dict(x=features.tolist(),gain=gains,base=unchanged.tolist(),actions=actions.tolist(),passed=passed.tolist())


def run():
    out=Path(tempfile.mkdtemp(prefix='one-check-localization-',dir=ROOT))
    plan=dict(primary='Visual edit-over-keep margin chooses one of four fitted tracks vs exact uniform track, joint selected 10 Hz matches. Every track has its own fixed image-proposed nonzero edit. Each deployed arm evaluates one candidate and common incumbent using identical phase guard.',
              secondary='Template improvement for same proposed action; within-scene centered ridge from verified individual gains on 30 environmental sources, evaluated on 27 shifted and 18 other sources; within-scene shuffled labels and evaluation-only best owner.',
              design='Enumerate all four potential outcomes offline to compare matched one-candidate policies, with no waveform scores exposed to router. Frozen cached fits, known count, synthetic straight sweeps on real recordings.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    archive=prior.study.run(proposal_test=compare)
    rows=json.loads((archive/'results.json').read_text())
    train=[r for r in rows if r['cohort']=='environmental']
    x=np.array([r['proposal_test']['x'] for r in train])
    x=(x-x.mean(1,keepdims=True)).reshape(-1,x.shape[-1])
    scale=np.maximum(x.std(0),1e-6)
    x=x/scale
    y=np.array([r['proposal_test']['gain'] for r in train])[:,:,0]
    rng=np.random.default_rng(261114)
    weights={}
    for k,target in [('trained',y),('shuffled',np.array([rng.permutation(a) for a in y]))]:
        reward=(target-target.mean(1,keepdims=True)).ravel()
        weights[k]=np.linalg.solve(x.T@x+.03*len(x)*np.eye(x.shape[1]),x.T@reward)
    np.savez(out/'weights.npz',scale=scale,**weights)
    results=[]
    for row in rows:
        r=row['proposal_test']
        x=np.array(r['x'])
        gain=np.array(r['gain'])
        routes=dict(visual=x[:,0],template=x[:,1],oracle=gain[:,0])
        routes.update({k:x/scale@w for k,w in weights.items()})
        metrics={k:gain[np.argmax(s)].tolist() for k,s in routes.items()}
        metrics['uniform']=gain.mean(0).tolist()
        results.append(dict(cohort=row['cohort'],source=row['source'],seed=row['seed'],layout=row['layout'],base=r['base'],gains=metrics))
    summary={}
    for cohort in ('shifted','third','environmental'):
        subset=[r for r in results if r['cohort']==cohort]
        base=np.sum([r['base'] for r in subset],axis=0)
        summary[cohort]={k:(base+np.sum([r['gains'][k] for r in subset],axis=0)).tolist() for k in subset[0]['gains']}
        summary[cohort]['untouched']=base.tolist()
    assert len(results)==450
    (out/'results.json').write_text(json.dumps(results))
    (out/'summary.json').write_text(json.dumps(dict(archive=archive.name,totals=summary),indent=2))
    print(out,summary)


if __name__=='__main__':
    run()
