"""Learn to route an observation to a single edit vocabulary before screening."""
from concurrent.futures import ProcessPoolExecutor
import json
import tempfile
from pathlib import Path

import numpy as np

from . import visual_bend_transfer as bend

ROOT = bend.base.prior.ROOT


def observe(x,y,p,profile):
    fit = bend.base.study.verifier.fit
    estimate = fit.predict(x,p,'rss')
    residual = y-estimate
    shape = np.interp(x[:,0],bend.GRID,profile)
    measures=[]
    for owner in range(4):
        moved = p.copy()
        moved[owner,:2] += .001
        gradient = fit.predict(x,moved,'rss')-estimate
        # First-order evidence for uniform or curved displacement; no menu evaluated.
        for mask in (np.ones(len(x)),shape):
            g = gradient*mask
            corr = abs(residual@g)/(np.linalg.norm(g)*np.linalg.norm(residual)+1e-12)
            measures.append(corr)
    pairs = np.array(measures).reshape(4,2)
    diff = pairs[:,1]-pairs[:,0]
    return np.r_[np.sort(pairs,axis=0).T.ravel(),np.sort(diff),np.mean(residual**2)]


def evaluate(job):
    i,record,profiles,seeds=job
    bend.SEEDS=seeds
    return bend.evaluate((i,record,profiles),observe)


def make_model(x,y):
    mean=x.mean(0)
    scale=np.maximum(x.std(0),1e-8)
    z=(x-mean)/scale
    w=np.linalg.solve(z.T@z+.03*len(x)*np.eye(z.shape[1]),z.T@(y-y.mean()))
    return mean,scale,w,float(y.mean())


def run():
    out=Path(tempfile.mkdtemp(prefix='bend-menu-router-',dir=ROOT))
    splits={'training':('floor-holdout-hghul_du',(30081,30082)),
            'evaluation':('nomination-holdout-eeq6qh14',(73611,73612))}
    plan=dict(splits=splits,primary='10 Hz selected matches: utility-supervised ridge vs training-best fixed menu, on disjoint sources and seeds. Balanced linear and curved scenes. One menu executed per routed prediction; both potential outcomes evaluated offline.',
              alternatives='Ridge for scene family vs within-paired-scene shuffled utility, each trained using the same 13 features and ridge penalty; fixed menus, known-family and best-outcome oracles.',
              budget='Shared features use four extra forward evaluations at 1 Hz perturbations on existing 288 observed bins. Routed policy then screens 16 edits, verifies four plus incumbent. Data are synthetic linear and +/-32 Hz parabolic foregrounds in previously used recordings.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    _,profiles=bend.lessons()
    profiles={k:profiles[k] for k in ('translate','visual')}
    split_rows={}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for split,(cohort,seeds) in splits.items():
            files=json.loads((ROOT/cohort/'manifest.json').read_text())
            jobs=[(i,f,profiles,seeds) for i,f in enumerate(files) if not f['silent']]
            rows=[r for batch in pool.map(evaluate,jobs) for r in batch]
            assert len(rows)==len(jobs)*12
            split_rows[split]=rows
            (out/(split+'.json')).write_text(json.dumps(rows))
    train,test=split_rows.values()
    assert {r['source'] for r in train}.isdisjoint(r['source'] for r in test)
    x=np.array([r['features'] for r in train])
    y=np.array([r['arms']['visual']['selected'][0]-r['arms']['translate']['selected'][0] for r in train])
    # Permute only within each matched curved/linear pair.
    assert all((a['source'],a['layout'],a['seed'])==(b['source'],b['layout'],b['seed']) and a['kind']!=b['kind'] for a,b in zip(train[::2],train[1::2]))
    rng=np.random.default_rng(17203)
    targets=dict(utility=y, family=np.array([1 if r['kind']=='curved' else -1 for r in train]),shuffled=np.concatenate([rng.permutation(pair) for pair in y.reshape(-1,2)]))
    models={k:make_model(x,target) for k,target in targets.items()}
    np.savez(out/'weights.npz',**{k+str(i):a for k,v in models.items() for i,a in enumerate(v)})
    fixed='visual' if y.sum()>0 else 'translate'
    results=[]
    for r in test:
        arms=r['arms']
        choices=dict(translate='translate',visual='visual',fixed=fixed,
                     known_family='visual' if r['kind']=='curved' else 'translate',
                     oracle=max(arms,key=lambda a:arms[a]['selected'][0]))
        for k,(mean,scale,w,bias) in models.items():
            choices[k]='visual' if ((np.array(r['features'])-mean)/scale)@w+bias>0 else 'translate'
        results.append(dict(source=r['source'],seed=r['seed'],layout=r['layout'],kind=r['kind'],choices=choices,
                            hits={k:arms[v]['selected'] for k,v in choices.items()}))
    summary={}
    for kind in ('all','curved','linear'):
        g=[r for r in results if kind=='all' or r['kind']==kind]
        summary[kind]={k:dict(hits=np.sum([r['hits'][k] for r in g],axis=0).tolist(),
                              visual_choices=sum(r['choices'][k]=='visual' for r in g)) for k in results[0]['choices']}
    (out/'results.json').write_text(json.dumps(results))
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out,summary)


if __name__=='__main__':
    run()
