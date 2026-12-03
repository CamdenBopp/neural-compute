"""Train an edit veto on measured gains from the fitter and transfer across sources."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import gate_on_fitted_tracks as study

ROOT=study.ROOT


def waveform_features(ends,actions,profile,mix,indices=None):
    if indices is None:
        indices=(np.arange(4)[:,None]*2000+1000)+np.arange(-128,128)
    t=indices/study.prior.audio.RATE
    cycles=ends[:,0]*t[:,:,None]+np.diff(ends).ravel()*t[:,:,None]**2/2
    grid=study.prior.study.GRID
    field=study.prior.edits(grid,profile)
    integral=np.column_stack([np.zeros(5),np.cumsum((field[:,:-1]+field[:,1:])/2*np.diff(grid),axis=1)])
    losses=[]
    for i in range(-1,4):
        c=cycles.copy()
        if i>=0:
            c[:,:,i]+=np.interp(t,grid,integral[actions[i]])
        phase=2*np.pi*c
        basis=np.concatenate((np.cos(phase),np.sin(phase)),axis=2)
        errors=[]
        for b,y in zip(basis,mix[indices],strict=True):
            coeff=np.linalg.lstsq(b[:128],y[:128],rcond=1e-5)[0]
            errors.append(np.mean((b[128:]@coeff-y[128:])**2))
        losses.append(errors)
    loss=np.array(losses)
    rel=(loss[0]-loss[1:])/(1e-9+loss[0]+loss[1:])
    delta=loss[0]-loss[1:]
    return np.column_stack((rel.mean(1),rel.std(1),rel.min(1),rel.max(1),(rel>0).mean(1),
                            delta.mean(1)-delta.std(1,ddof=1)/2))


def train(rows,phase=False,shuffle=False):
    x=np.vstack([features(r,phase) for r in rows])
    active=np.ravel([r['actions']['visual'] for r in rows])!=0
    x=x[active]
    y=np.ravel([r['single_delta'] for r in rows])[active]
    if shuffle:
        y=np.random.default_rng(43128).permutation(y)
    mean=x.mean(0); scale=np.maximum(x.std(0),1e-8)
    z=(x-mean)/scale
    w=np.linalg.solve(z.T@z+.03*len(x)*np.eye(z.shape[1]),z.T@(y-y.mean()))
    return mean,scale,w,y.mean()


def features(r,phase):
    return np.column_stack((r['features'],r['phase'])) if phase else np.asarray(r['features'])


def run():
    out=Path(tempfile.mkdtemp(prefix='consequence-gate-',dir=ROOT))
    plan=dict(train='30 environmental sources',primary='Train on single-edit changes in actual 10 Hz matches. Same six features, ridge 0.03*N, accept positive predicted gain. Test vs untouched on 27 shifted sources. Third 18-source cohort checks replication.',
              secondary='Add phase features from 1024 waveform samples; compare to a fixed positive one-standard-error phase rule with exactly the same samples. Shuffled-target control for combined features. Final scores rematch four tracks jointly. No cutoff tuning.',
              limitations='Archived real backgrounds and synthetic linear sweeps. Third sources were used in previous artificial-defect gate development. No third source fits train this gate.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    archive=study.run(audit=True,export_training=True)
    rows=json.loads((archive/'results.json').read_text())
    dev=[r for r in rows if r['cohort']=='environmental']
    models={k:train(dev,phase,shuffle) for k,phase,shuffle in [('consequence',False,False),('with_phase',True,False),('shuffled',True,True)]}
    np.savez(out/'weights.npz',**{k+str(i):v for k,m in models.items() for i,v in enumerate(m)})
    records=[]
    for r in rows:
        if r['cohort']=='environmental':
            continue
        assert r['source'] not in {s['source'] for s in dev}
        active=np.asarray(r['actions']['visual'])!=0
        arms={'untouched':np.zeros(4,bool),'old_gate':np.asarray(r['actions']['learned'])!=0,
              'phase_rule':np.asarray(r['phase'])[:,-1]>0}
        for k,(mean,scale,w,b) in models.items():
            arms[k]=((features(r,k!='consequence')-mean)/scale)@w+b>0
        outcomes={}
        for k,accept in arms.items():
            mask=active&accept
            index=int(mask@np.array([8,4,2,1]))
            outcomes[k]=[r['subset10'][index],r['subset25'][index],int(mask.sum())]
        assert outcomes['old_gate'][:2]==r['hits']['learned']
        records.append(dict(source=r['source'],cohort=r['cohort'],seed=r['seed'],outcomes=outcomes))
    totals={c:{k:np.sum([r['outcomes'][k] for r in records if r['cohort']==c],axis=0).tolist() for k in records[0]['outcomes']} for c in ['shifted','third']}
    (out/'results.json').write_text(json.dumps(records))
    (out/'summary.json').write_text(json.dumps(dict(archive=archive.name,totals=totals),indent=2))
    print(out,totals)


if __name__=='__main__':
    run()
