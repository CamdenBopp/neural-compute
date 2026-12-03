"""Compare selective track replacement with an independent four-step restart."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import route_sweep_direction as route


def mse(x, y, tracks):
    return float(np.mean((route.fit.predict(x, tracks, 'rss')-y)**2))


def extend(x,y,tracks,net,seed,scene,slot):
    predicted = route.fit.predict(x,tracks,'rss')
    residual = np.sqrt(np.maximum(y*y-predicted**2,0))
    branch = int(route.evidence(x,residual).sum()>0)
    return route.trial(x,y,tracks,net,seed,scene,slot,branch)


def build(x,y,net,seed,scene):
    tracks = np.empty((0,3))
    for slot in range(4):
        tracks = extend(x,y,tracks,net,seed,scene,slot)
    return tracks


def run():
    out = Path(tempfile.mkdtemp(prefix='replace-tracks-',dir=route.audio.m.ROOT))
    plan = dict(seed=531806,scenes=120,fit=192,select=96,audit=96,
                primary='matched tracks after four leave-one-out replacements vs full restart, eight proposal searches in each arm',
                secondary='one replacement targeting smallest validation loss after deletion vs balanced arbitrary deletion',
                gates='select lowest validation magnitude MSE among original and eligible candidates; unchanged wins ties',
                metric='one-to-one matches at mean absolute frequency error <=25 Hz; four known linear tracks; clean audio',
                checkpoints='three frozen image then audio proposal networks, rotated within each orientation condition')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets = []
    for i in range(3):
        with np.load(route.base.refine.div.SOURCE/f'{i}-image.npz') as weights:
            nets.append(dict(weights))
    rows = []
    for scene in range(plan['scenes']):
        x,y,start,end = route.observations(plan['seed'],scene,scene%5)
        net = nets[(scene//5)%3]
        fit_x,fit_y = x[:192],y[:192]
        vx,vy = x[192:288],y[192:288]
        original = build(fit_x,fit_y,net,plan['seed'],scene)
        proposals = [original]
        drop_error = []
        for slot in range(4):
            kept = np.delete(original,slot,axis=0)
            drop_error.append(mse(vx,vy,kept))
            proposals.append(extend(fit_x,fit_y,kept,net,131379,scene,4))
        proposals.append(build(fit_x,fit_y,net,915436,scene))
        validation = [mse(vx,vy,p) for p in proposals]
        arms = {'original':[0], 'weakest':[0,1+int(np.argmin(drop_error))],
                'balanced':[0,1+(scene//5)%4], 'all replacements':[0,1,2,3,4], 'restart':[0,5]}
        choices = {arm:min(options,key=validation.__getitem__) for arm,options in arms.items()}
        rows.append(dict(scene=scene,rising=scene%5,deletion_mse=drop_error,choices=choices,
                         validation=validation,audit=[mse(x[288:],y[288:],p) for p in proposals],
                         hits=[route.base.count.matches(p,start,end) for p in proposals]))
    (out/'results.json').write_text(json.dumps(rows))
    for arm in arms:
        delta = np.array([r['hits'][r['choices'][arm]]-r['hits'][0] for r in rows])
        print(arm,sum(r['hits'][r['choices'][arm]] for r in rows),sum(delta>0),sum(delta<0))
    print(out)


if __name__=='__main__':
    run()
