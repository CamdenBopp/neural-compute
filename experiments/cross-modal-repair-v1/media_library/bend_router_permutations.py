"""Conditional label-permutation sensitivity for the frozen menu-router study."""
import argparse
import json
from pathlib import Path

import numpy as np
from .bend_menu_router import make_model


def run(out):
    train,test=[json.loads((out/f'{split}.json').read_text()) for split in ('training','evaluation')]
    def rewards(rows):
        return np.array([r['arms']['visual']['selected'][0]-r['arms']['translate']['selected'][0] for r in rows])
    y,dy=rewards(train),rewards(test)
    x=np.array([r['features'] for r in train])
    xt=np.array([r['features'] for r in test])
    mean,scale,w,bias=make_model(x,y)
    z=(x-mean)/scale
    # Linearity permits all shuffled fits to share one fixed matrix solve.
    kernel=((xt-mean)/scale)@np.linalg.solve(z.T@z+.03*len(x)*np.eye(z.shape[1]),z.T)
    rng=np.random.default_rng(21893)
    pairs=y.reshape(-1,2)
    swap=rng.integers(2,size=(1000,len(pairs),1)).astype(bool)
    null=np.where(swap,pairs[:,::-1],pairs).reshape(1000,-1)
    scores=kernel@(null-bias).T+bias
    gains=dy@(scores>0)
    observed=int(dy@((((xt-mean)/scale)@w+bias)>0))
    assert observed==2
    summary=dict(observed=observed, train_informative=int(np.count_nonzero(y)),test_informative=int(np.count_nonzero(dy)),
                 conditional_null_histogram={str(k):int(sum(gains==k)) for k in np.unique(gains)},
                 fraction_at_least_observed=float(np.mean(gains>=observed)))
    (out/'permutation-audit.json').write_text(json.dumps(summary,indent=2))
    print(summary)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    run(parser.parse_args().directory)
