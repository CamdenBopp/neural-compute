"""Learn to route a single sweep search using numerical feedback from two trials."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import sweep_direction_transfer as base

audio = base.audio
fit = base.count.fit
ARMS = ('alternate', 'vote', 'learned', 'both')


def observations(seed, scene, rising):
    rng = np.random.default_rng([seed, scene])
    hi = audio.LOW + audio.BAND * rng.uniform(.4, .94, 4)
    lo = hi - audio.BAND * rng.uniform(.06, .38, 4)
    up = np.arange(4) < rising
    start, end = np.where(up, lo, hi), np.where(up, hi, lo)
    _, x, y = audio.capture(start, end, rng.uniform(.45, 1, 4), rng.uniform(0, 2*np.pi, 4))
    ids = rng.choice(len(x), 384, replace=False)
    return x[ids], np.rint(255*y[ids])/255, start, end


def evidence(x, residual):
    # Project sparse energy onto candidate lines in either orientation.
    features = []
    for slope in (.08, .16, .24, .32, .40):
        powers = []
        for sign in (-1, 1):
            midpoint = x[:,1] - sign*slope*(x[:,0]-.5)
            bins = np.clip(np.floor(midpoint*24).astype(int), 0, 23)
            energy = np.bincount(bins, weights=residual**2, minlength=24)
            support = np.bincount(bins, minlength=24)
            powers.append(np.sort(energy/(support+2))[-3:])
        features.extend(powers[1] - powers[0])
    return np.array(features)


def trial(x, y, tracks, net, seed, scene, slot, branch):
    coords = x.copy()
    if branch:
        coords[:,1] = 1-coords[:,1]
    p, _ = base.refine.advance(coords, y, base.reflect_tracks(tracks) if branch else tracks,
                               np.random.default_rng([seed,scene,slot,branch]), net, 'three distinct')
    return base.reflect_tracks(p) if branch else p


def run():
    out = Path(tempfile.mkdtemp(prefix='route-sweeps-',dir=audio.m.ROOT))
    plan = dict(training_seed=87314,test_seed=401785,train_scenes=60,test_scenes=60,
                training_rising_counts=[0,2,4],test_rising_counts=[0,1,2,3,4],
                objective='ridge regression on difference of independent held-out MSE for two branch outputs',
                primary='learned vs alternating, matched tracks at one branch per slot on all test scenes',
                controls=list(ARMS), observations=192, feedback_points=192, ridge=0.2,
                limitations='four supplied tracks, supplied line projections and candidate reflections, clean linear chirps')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets = []
    for rep in range(3):
        with np.load(base.refine.div.SOURCE/f'{rep}-image.npz') as f:
            nets.append(dict(f))
    features, margins, rows = [], [], []
    for phase in ('train','test'):
        if phase=='test':
            a = np.array(features)
            scale = np.maximum(a.std(0),1e-8)
            a = a/scale
            weights = np.linalg.solve(a.T@a + plan['ridge']*len(a)*np.eye(a.shape[1]), a.T@np.array(margins))
            np.savez(out/'router.npz',scale=scale,weights=weights)
        for scene in range(plan[f'{phase}_scenes']):
            seed = plan['training_seed' if phase=='train' else 'test_seed']
            counts = plan['training_rising_counts' if phase=='train' else 'test_rising_counts']
            rising = counts[scene%len(counts)]
            x,y,start,end = observations(seed,scene,rising)
            net = nets[(scene//len(counts))%3]
            cache = {}
            for arm in (('collect',) if phase=='train' else ARMS):
                tracks = np.empty((0,3))
                decisions = []
                for slot in range(4):
                    predicted = fit.predict(x[:192],tracks,'rss')
                    f = evidence(x[:192],np.sqrt(np.maximum(y[:192]**2-predicted**2,0)))
                    if arm in ('collect','both'):
                        branches = (0,1)
                    elif arm=='alternate':
                        branches = ((slot+scene//len(counts))%2,)
                    elif arm=='vote':
                        branches = (int(f.sum()>0),)
                    else:
                        branches = (int((f/scale)@weights>0),)
                    candidates = []
                    for b in branches:
                        key = (slot,tracks.tobytes(),b)
                        if key not in cache:
                            cache[key] = trial(x[:192],y[:192],tracks,net,seed,scene,slot,b)
                        candidates.append(cache[key])
                    if arm=='collect':
                        losses = [np.mean((fit.predict(x[192:],p,'rss')-y[192:])**2) for p in candidates]
                        features.append(f)
                        margins.append(losses[0]-losses[1])
                    losses = [np.mean((fit.predict(x[:192],p,'rss')-y[:192])**2) for p in candidates]
                    best = int(np.argmin(losses))
                    tracks = candidates[best]
                    decisions.append(branches[best])
                if phase=='test':
                    rows.append(dict(scene=scene,rising=rising,arm=arm,decisions=decisions,
                                     searches=8 if arm=='both' else 4,
                                     hit=base.count.matches(tracks,start,end)))
        print(phase,'finished',out,flush=True)
    (out/'results.json').write_text(json.dumps(rows))
    for arm in ARMS:
        print(arm,[sum(r['hit'] for r in rows if r['rising']==n and r['arm']==arm) for n in range(5)])


if __name__=='__main__':
    run()
