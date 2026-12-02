"""Paired source-level uncertainty and repeated image-label shuffles."""
import argparse
import json
from pathlib import Path

import numpy as np

from . import learn_repair_selector as rank


def audit(directory):
    rows = json.loads((directory/'results.json').read_text())
    source = json.loads((directory/'protocol.json').read_text())['test_source']
    test = json.loads((directory.parent/source/'test.json').read_text())
    assert len(rows)==len(test)==120
    rng = np.random.default_rng(914)
    with np.load(directory/'visual-training.npz') as f:
        x,h = f['x'],f['h']
    # Same standardized ridge design for all shuffles.
    a = (x-x.mean(1,keepdims=True)).reshape(-1,x.shape[-1])
    scale = np.maximum(a.std(0),1e-8)
    a = a/scale
    solver = np.linalg.solve(a.T@a+.1*len(a)*np.eye(a.shape[1]),a.T)
    target = h[:,:,0]-h[:,:,0].mean(1,keepdims=True)
    weights = []
    for _ in range(200):
        weights.append((solver@np.take_along_axis(target,np.argsort(rng.random(target.shape),axis=1),axis=1).ravel())/scale)
    null = np.array(weights).T
    result = {}
    for gap in (40,80):
        g = [r for r in rows if r['gap']==gap]
        assert len(g)==60
        scores = np.zeros(null.shape[1],dtype=int)
        for r in test:
            if r['gap']==gap:
                idx = np.argmax(np.array(r['x'])@null,axis=0)
                scores += np.array(r['h'])[idx,0]
        d = {}
        for r in g:
            m = r['matches']
            d[r['source']] = d.get(r['source'],0)+m['image60'][0]-m['magnitude'][0]
        delta = np.array(list(d.values()))
        assert len(delta)==30
        result[gap] = dict(shuffle_percentiles=np.percentile(scores,[2.5,50,97.5]).tolist(),
                           wins=int(sum(delta>0)),ties=int(sum(delta==0)),losses=int(sum(delta<0)),
                           mean_per_eight=float(delta.mean()),interval=np.quantile(rng.choice(delta,(20000,len(delta))).mean(1),[.025,.975]).tolist())
    (directory/'audit.json').write_text(json.dumps(result,indent=2))
    print(result)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    audit(parser.parse_args().directory)
