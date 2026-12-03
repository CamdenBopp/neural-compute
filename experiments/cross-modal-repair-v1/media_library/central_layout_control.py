"""Independent replay with central-pair matching and a weakest-track support rule."""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from . import layout_curriculum as experiment

rank=experiment.rank


def measure(data):
    t=np.linspace(0,1,101)
    truth=data['start'][:2,None]*(1-t)+data['end'][:2,None]*t
    central=[]
    support=[]
    for p in data['bank']:
        pred=500+1000*(p[:,:1]*(1-t)+p[:,1:2]*t)
        ok=abs(pred[:,None]-truth[None,:]).mean(2)<=10
        central.append(max(int(ok[i,0])+int(ok[j,1]) for i,j in itertools.permutations(range(4),2)))
        power=rank.study.study.route.fit.fields(data['valid'],p)**2
        total=power.sum(1)
        error=(np.sqrt(total)-data['target'])**2
        reduced=np.sqrt(np.maximum(total[:,None]-power,0))
        support.append(float(np.min(np.mean((reduced-data['target'][:,None])**2-error[:,None],axis=0))))
    return central,int(np.argmax(support))


def run(out):
    plan=json.loads((out/'protocol.json').read_text())
    (out/'central-protocol.json').write_text(json.dumps(dict(metric='recover each of two central truths using distinct predictions within mean 10 Hz; flank correctness unrestricted',
          control='choose candidate maximizing weakest increase in validation MSE when a track is removed, track-only predictions, no layout identity or fitted weights; secondary diagnostic'),indent=2))
    files=json.loads((experiment.root/'floor-holdout-hghul_du/manifest.json').read_text())
    nets=[]
    for i in range(3):
        with np.load(rank.study.study.route.base.refine.div.SOURCE/f'{i}-image.npz') as f:
            nets.append(dict(f))
    _,coords,_=rank.audio.spectrogram(np.ones(rank.audio.RATE))
    grid={tuple(c):i for i,c in enumerate(coords)}
    rows=[]
    for i,r in enumerate(files):
        noise=rank.study.field.recorded(rank.study.field.DATA/r['filename'])
        for k in range(2):
            scene=2*i+k
            for layout in ('parallel','offcenter','near'):
                d=experiment.lesson(plan['test_seed'],scene,layout,nets[scene%3],grid,noise,audit=True)
                central,idx=measure(d)
                rows.append(dict(scene=scene,layout=layout,hits=d['h'].tolist(),central=central,idx=idx))
    (out/'central-results.json').write_text(json.dumps(rows))
    print(out,'central replay finished',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    run(parser.parse_args().directory)
