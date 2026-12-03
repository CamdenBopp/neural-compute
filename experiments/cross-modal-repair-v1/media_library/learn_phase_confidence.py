"""Can a small supervised verifier select useful edits under signal-family shift?"""
import argparse
import json
import tempfile
from pathlib import Path

import numpy as np
from .phase_track_verifier import ROOT


def features(scores):
    loss = np.asarray(scores)
    # Within-block normalization prevents loud excerpts dominating every example.
    gain = (loss[:1]-loss[1:]) / np.maximum(loss[:1]+loss[1:],1e-12)
    return np.column_stack((gain.mean(1),gain.std(1),gain.min(1),gain.max(1),
                            (gain>0).mean(1), (gain[:,:,0]*gain[:,:,1]).mean(1)))


def index(rows):
    return {(r['source'],r['seed'],r['layout']):r for r in rows}


def run(testdir):
    out = Path(tempfile.mkdtemp(prefix='learn-phase-confidence-',dir=ROOT))
    source = ROOT/'phase-track-verifier-7zmqr19f'
    protocol = dict(train=source.name,test=testdir.name,
                    primary='Ridge using both scores versus fixed guarded phase in each of linear, curved and interrupted held-out scenes. Freeze before training. Four edits per scene; predict change in 10 Hz matches, keep incumbent when every prediction <=0.',
                    controls='Phase-only using the five phase statistics, within-scene shuffled edit rewards (one seed). Standardize on training only; ridge penalty 0.01 times number of training edits. Uses true synthetic training labels.')
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2))
    tables = json.loads((source/'protocol.json').read_text())['cohorts']
    train = json.loads((source/'results.json').read_text())
    X,Y = [],[]
    for cohort,(n,f,_) in tables.items():
        noms = index(json.loads((ROOT/n/'results.json').read_text()))
        fits = index(json.loads((ROOT/f/'results.json').read_text()))
        for r in train:
            if r['cohort']!=cohort:
                continue
            key = r['source'],r['seed'],r['layout']
            ids = noms[key]['arms']['per_component']['ids']
            hits = np.asarray(fits[key]['hits'])[ids,0]
            X.append(features(r['arms']['per_component']['scores']))
            Y.append(hits[1:]-hits[0])
    x,y = np.vstack(X),np.ravel(Y)
    mean,scale = x.mean(0),np.maximum(x.std(0),1e-9)
    x = (x-mean)/scale
    rng = np.random.default_rng(98531)
    weights={}
    for name,cols,target in [('both',range(11),y),('phase_only',[0,2,4,6,8],y),
                             ('shuffled',range(11),np.concatenate([rng.permutation(a) for a in Y]))]:
        sub = x[:,cols]
        w = np.linalg.solve(sub.T@sub+.01*len(x)*np.eye(len(cols)),sub.T@(target-target.mean()))
        weights[name]=np.zeros(11)
        weights[name][list(cols)]=w
    np.savez(out/'weights.npz',mean=mean,scale=scale,bias=y.mean(),**weights)
    test=json.loads((testdir/'results.json').read_text())
    assert {r['source'] for r in train}.isdisjoint(r['source'] for r in test)
    rows=[]
    for r in test:
        z = (features(r['scores'])-mean)/scale
        arms = dict(r['outcome'])
        for name,w in weights.items():
            choice = np.argmax(np.r_[0,z@w+y.mean()])
            arms[name]=r['hits'][choice]
        rows.append({**{k:r[k] for k in ('source','seed','layout','kind')},'arms':arms})
    totals={kind:{name:np.sum([r['arms'][name] for r in rows if r['kind']==kind],axis=0).tolist()
                  for name in rows[0]['arms']} for kind in sorted({r['kind'] for r in rows})}
    (out/'results.json').write_text(json.dumps(rows))
    (out/'summary.json').write_text(json.dumps(totals,indent=2))
    print(out,totals)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('data',type=Path)
    run(parser.parse_args().data)
