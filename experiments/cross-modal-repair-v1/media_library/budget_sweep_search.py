"""Decide online when to spend a single extra sweep search."""
from pathlib import Path
import json
import tempfile

import numpy as np

from . import route_sweep_direction as route


def alternatives(seed, scene, net):
    coords, values, start, end = route.observations(seed, scene, scene % 5)
    x, y = coords[:192], values[:192]
    cache = {}
    states = []
    hits = []
    for extra in (-1, 0, 1, 2, 3):
        tracks = np.empty((0, 3))
        for slot in range(4):
            before = route.fit.predict(x, tracks, 'rss')
            residual = np.sqrt(np.maximum(y*y - before*before, 0))
            votes = route.evidence(x, residual)
            default = int(votes.sum() > 0)
            options = []
            for branch in ([default, 1-default] if slot == extra else [default]):
                key = (tracks.tobytes(), slot, branch)
                if key not in cache:
                    proposed = route.trial(x, y, tracks, net, seed, scene, slot, branch)
                    error = np.mean((route.fit.predict(x, proposed, 'rss') - y)**2)
                    cache[key] = (error, proposed)
                options.append(cache[key])
            loss, tracks = min(options, key=lambda item: item[0])
            if extra == -1:
                initial = np.mean((before-y)**2)
                states.append([abs(votes.sum())/(abs(votes).sum()+1e-12),
                               loss/(initial+1e-12), initial, loss, float(residual.max())])
        hits.append(route.base.count.matches(tracks, start, end))
    return states, hits


def fit_controller(x, hits):
    # Least-squares optimal stopping. Waiting inherits the later policy's outcome.
    future = hits[:, 3].copy()
    models = []
    for slot in (2, 1, 0):
        a = x[:, slot]
        mean, scale = a.mean(0), np.maximum(a.std(0), 1e-8)
        z = (a-mean)/scale
        delta = hits[:, slot] - future
        coef = np.linalg.solve(z.T@z + .2*len(z)*np.eye(z.shape[1]), z.T@(delta-delta.mean()))
        bias = delta.mean()
        future = np.where(z@coef + bias > 0, hits[:, slot], future)
        models.append(dict(mean=mean.tolist(), scale=scale.tolist(), coef=coef.tolist(), bias=float(bias)))
    return models[::-1]


def spend(states, models):
    for slot, model in enumerate(models):
        score = ((states[slot]-model['mean'])/model['scale']) @ model['coef'] + model['bias']
        if score > 0:
            return slot
    return 3


def run():
    out = Path(tempfile.mkdtemp(prefix='budget-sweeps-', dir=route.audio.m.ROOT))
    plan = dict(train=[719583,75],test=[506214,90],primary='held-out matched tracks, learned online allocation vs training-best fixed slot, both five searches',
                route='fixed residual energy vote; evaluate second direction once then select by fit MSE',
                learning='three standardized linear stopping rules, ridge 0.2, target final matched track count from exhaustive training rollouts',
                controls='four searches, each of four fixed allocations, per-scene hindsight upper bound; ties in fixed training totals favor earliest',
                counts='four clean linear sweeps, zero through four rising evenly represented')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets = []
    for rep in range(3):
        with np.load(route.base.refine.div.SOURCE/f'{rep}-image.npz') as checkpoint:
            nets.append(dict(checkpoint))
    for phase in ('train','test'):
        seed, size = plan[phase]
        rows = []
        for scene in range(size):
            state, hits = alternatives(seed,scene,nets[(scene//5)%3])
            rows.append(dict(scene=scene,rising=scene%5,state=state,baseline=hits[0],slots=hits[1:]))
        x = np.array([r['state'] for r in rows])
        h = np.array([r['slots'] for r in rows])
        if phase=='train':
            models = fit_controller(x,h)
            fixed = int(np.argmax(h.sum(0)))
            (out/'policy.json').write_text(json.dumps(dict(fixed=fixed,models=models),indent=2))
        for i,r in enumerate(rows):
            slot = spend(x[i],models)
            r.update(chosen=slot,learned=r['slots'][slot],fixed=r['slots'][fixed])
        (out/f'{phase}.json').write_text(json.dumps(rows))
        print(phase,out.name,'fixed slot',fixed,'all fixed',h.sum(0),'learned',sum(r['learned'] for r in rows),
              'baseline',sum(r['baseline'] for r in rows),'hindsight',h.max(1).sum(),flush=True)


if __name__=='__main__':
    run()
