"""Test paired versus one-sided initialization when a fitted track may hide two."""
import itertools
import json
from pathlib import Path
import tempfile

import numpy as np

from . import replace_sweep_tracks as repair

route = repair.route


def recording(seed, scene, gap, *, include_waveform=False, crossing=False, pair_gaps=None):
    rng = np.random.default_rng([seed, scene])
    center = rng.uniform(950,1050)
    drift = rng.uniform(55,130)*(-1 if scene%2 else 1)
    midpoints = np.array([center-gap/2,center+gap/2,rng.uniform(660,740),rng.uniform(1260,1340)])
    slopes = np.array([drift,drift,rng.uniform(-150,150),rng.uniform(-150,150)])
    if crossing:
        midpoints[:2] = center
        slopes[:2] += np.array([-2*gap,2*gap])
    if pair_gaps is not None:
        left,right = pair_gaps
        midpoints[:2] = center + np.array([-1,1])*(left+right)/4
        slopes[:2] = drift + np.array([-1,1])*(right-left)/2
    start, end = midpoints-slopes/2, midpoints+slopes/2
    waveform,x,y = route.audio.capture(start,end,rng.uniform(.5,1,4),rng.uniform(0,2*np.pi,4))
    idx = rng.choice(len(x),384,replace=False)
    sampled = (x[idx],np.rint(y[idx]*255)/255,start,end)
    return (*sampled, waveform) if include_waveform else sampled


def candidates(original, x, y, joint):
    yield original
    for anchor,other in itertools.permutations(range(4),2):
        for sign in (-1,1):
            p = original.copy()
            p[other] = p[anchor]
            # Split power between the two guesses before joint numerical refinement.
            p[[anchor,other],2] /= np.sqrt(2)
            p[other,:2] += sign*.05
            if joint:
                p[[anchor,other],:2] -= sign*.025
            yield route.fit.tune(x,y,p,'rss')


def run():
    out = Path(tempfile.mkdtemp(prefix='split-sweeps-',dir=route.audio.m.ROOT))
    plan = dict(seed=750321,paired_scenes=48,gaps_hz=[40,140],fit=192,validation=96,audit=96,
                primary='joint versus one-sided total unique track matches on 40 Hz scenes',
                details='24 candidate fits per arm plus unchanged fit; move two initial frequencies around the anchor or only one from it; both start 50 Hz apart and share power; jointly optimize all four tracks',
                selection='lowest held-out validation MSE, unchanged wins ties',
                control='same wave amplitudes, phases, slopes, outer tracks and probe coordinates across gaps')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets = []
    for k in range(3):
        with np.load(route.base.refine.div.SOURCE/f'{k}-image.npz') as f:
            nets.append(dict(f))
    rows = []
    for scene in range(plan['paired_scenes']):
        for gap in plan['gaps_hz']:
            x,y,start,end = recording(plan['seed'],scene,gap)
            prior = repair.build(x[:192],y[:192],nets[scene%3],plan['seed'],scene)
            for arm in ('one-sided','joint'):
                proposals = list(candidates(prior,x[:192],y[:192],arm=='joint'))
                val = [repair.mse(x[192:288],y[192:288],p) for p in proposals]
                idx = int(np.argmin(val))
                hits = [route.base.count.matches(p,start,end) for p in proposals]
                rows.append(dict(scene=scene,gap=gap,arm=arm,chosen=idx,hits=hits,validation=val,
                                 audit=repair.mse(x[288:],y[288:],proposals[idx]),tracks=proposals[idx].tolist()))
    (out/'results.json').write_text(json.dumps(rows))
    for gap in plan['gaps_hz']:
        for arm in ('one-sided','joint'):
            g = [r for r in rows if (r['gap'],r['arm'])==(gap,arm)]
            print(gap,arm,*[sum(h) for h in zip(*[(r['hits'][0],r['hits'][r['chosen']],max(r['hits'])) for r in g])])
    print(out)


if __name__=='__main__':
    run()
