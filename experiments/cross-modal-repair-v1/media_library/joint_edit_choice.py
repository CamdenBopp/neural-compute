"""Select an owner and a signed edit jointly before spending one waveform check."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np
from . import one_check_family_shift as prior

ROOT=prior.ROOT


def design(obs,templates):
    mean,scale,w,b=prior.router.classifier()
    z=np.column_stack((obs/16,(obs/16)**2))
    scores=(z-mean)/scale@w+b
    errors=((obs[:,None,:]-templates)**2).mean(2)/256
    blocks=[]
    for a in range(1,5):
        local=np.column_stack((scores[:,a]-scores[:,0],errors[:,0]-errors[:,a],
                               scores[:,a],errors[:,a],obs.std(1)/16,abs(obs).mean(1)/16))
        blocks.append(np.column_stack((local,local*(a>=3),np.full(4,int(a>=3)))))
    return np.stack(blocks,axis=1).reshape(16,-1)


def run(archive):
    out=Path(tempfile.mkdtemp(prefix='joint-edit-choice-',dir=ROOT))
    plan=dict(primary='Train on linear plus curved and interrupted scenes from 18 sources; test pooled model on 27 disjoint sources. 10 Hz curved matches versus frozen straight-trained sequential router. Also check opposite direction of split.',
              controls='One candidate check per scene. Compare against architecture-only sequential ranking trained on the same outcome labels and features, and shuffled within-scene joint labels. Fit ridge 0.03*N within scene centered features and targets. Do not supply foreground family to decision.',
              scope='Offline enumeration supplies potential training outcomes. Inference uses only strip features. Both evaluated cohorts previously studied.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=json.loads((archive/'results.json').read_text())
    templates=prior.FEATURES.edits(prior.FEATURES.TIMES,prior.FEATURES.study.lessons()[1]['visual'])
    x=np.stack([design(np.array(r['obs']),templates) for r in rows])
    rewards=np.array([np.array(r['raw'])[:,:,0]*r['gate'] for r in rows]).reshape(-1,16)
    owners=4*np.arange(4)+np.array([r['action'] for r in rows])
    summary={}
    results=[]
    models={}
    for train_name,test_name in [('environmental','shifted'),('shifted','environmental')]:
        train=np.array([r['cohort']==train_name for r in rows]); test=~train
        assert {r['source'] for r in rows if r['cohort']==train_name}.isdisjoint(r['source'] for r in rows if r['cohort']==test_name)
        selected={}
        for policy in ('joint','sequential','shuffle'):
            opts=owners if policy=='sequential' else np.broadcast_to(np.arange(16),(len(rows),16))
            groups=np.arange(len(rows))[:,None]
            features=x[groups,opts]
            target=rewards[groups,opts][train]
            z=features[train]
            z=(z-z.mean(1,keepdims=True)).reshape(-1,z.shape[-1])
            scale=np.maximum(z.std(0),1e-6);z=z/scale
            if policy=='shuffle':
                rng=np.random.default_rng(19931)
                target=np.array([rng.permutation(v) for v in target])
            y=(target-target.mean(1,keepdims=True)).ravel()
            w=np.linalg.solve(z.T@z+.03*len(x[train])*opts.shape[1]*np.eye(z.shape[1]),z.T@y)/scale
            models[test_name+'_'+policy]=w
            pick=(features[test]@w).argmax(1)
            selected[policy]=opts[test][np.arange(test.sum()),pick]
        group=[r for r,t in zip(rows,test,strict=True) if t]
        summary[test_name]={}
        for i,r in enumerate(group):
            raw=np.array(r['raw']).reshape(16,2)*np.array(r['gate']).reshape(16,1)
            gains={k:raw[int(picks[i])].tolist() for k,picks in selected.items()}
            gains['frozen']=r['selected']['trained']
            results.append(dict(cohort=test_name,source=r['source'],kind=r['kind'],seed=r['seed'],base=r['base'],gains=gains))
        for kind in prior.signal.KINDS:
            g=[r for r in results if r['cohort']==test_name and r['kind']==kind]
            base=np.sum([r['base'] for r in g],axis=0)
            summary[test_name][kind]={k:(base+np.sum([r['gains'][k] for r in g],axis=0)).tolist() for k in g[0]['gains']}
    np.savez(out/'weights.npz',**models)
    (out/'results.json').write_text(json.dumps(results))
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out,summary)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('archive')
    run(ROOT/parser.parse_args().archive)
