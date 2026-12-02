"""Replay the learned stopping rule with just five actual proposal calls per scene."""
import argparse
import json
from pathlib import Path

import numpy as np

from . import budget_sweep_search as study

route = study.route


def estimate(x, y, net, seed, scene, models):
    tracks = np.empty((0, 3))
    used_at = None
    calls = 0
    for slot in range(4):
        before = route.fit.predict(x, tracks, 'rss')
        residual = np.sqrt(np.maximum(y*y-before*before, 0))
        votes = route.evidence(x,residual)
        branch = int(votes.sum()>0)
        first = route.trial(x,y,tracks,net,seed,scene,slot,branch)
        calls += 1
        error = np.mean((route.fit.predict(x,first,'rss')-y)**2)
        initial = np.mean((before-y)**2)
        if used_at is None:
            state = np.array([abs(votes.sum())/(abs(votes).sum()+1e-12),error/(initial+1e-12),
                              initial,error,residual.max()])
            if slot == 3:
                use = True
            else:
                model = models[slot]
                use = ((state-model['mean'])/model['scale']) @ model['coef'] + model['bias'] > 0
            if use:
                other = route.trial(x,y,tracks,net,seed,scene,slot,1-branch)
                calls += 1
                if np.mean((route.fit.predict(x,other,'rss')-y)**2) < error:
                    first = other
                used_at = slot
        tracks = first
    return tracks,used_at,calls


def verify(out):
    policy = json.loads((out/'policy.json').read_text())
    seed, size = json.loads((out/'protocol.json').read_text())['test']
    expected = json.loads((out/'test.json').read_text())
    assert len(expected)==size
    nets = []
    for k in range(3):
        with np.load(route.base.refine.div.SOURCE/f'{k}-image.npz') as f:
            nets.append(dict(f))
    for row in expected:
        scene = row['scene']
        x,y,start,end = route.observations(seed,scene,row['rising'])
        p,slot,calls = estimate(x[:192],y[:192],nets[(scene//5)%3],seed,scene,policy['models'])
        assert (slot,calls,route.base.count.matches(p,start,end)) == (row['chosen'],5,row['learned'])
    print(f'All {size} online replays matched using {5*size} searches.')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    verify(parser.parse_args().directory)
