"""Learn to rank frozen repair candidates and test transfer to a different spacing."""
import itertools
import json
from pathlib import Path
import tempfile

import numpy as np

from . import floor_source_holdout as study

audio = study.audio


def features(bank,x,target):
    rows = []
    for p in bank:
        pred = study.study.route.fit.predict(x,p,'rss')
        floor_free = np.abs(target-pred)
        gain = (target@pred)/max(pred@pred,1e-10)
        residual = target-gain*pred
        errors = [np.mean(floor_free**2),floor_free.mean(),np.mean(residual**2),
                  np.mean(residual[target>=np.median(target)]**2),np.quantile(floor_free,.9)]
        distances = [np.mean(np.abs(a[:2]-b[:2])) for a,b in itertools.combinations(p,2)]
        rows.append(errors+sorted(distances)+sorted(p[:,2])+sorted(np.abs(p[:,1]-p[:,0])))
    return np.array(rows)


def fit(rows, columns):
    x = np.vstack([r['x'][:,columns]-r['x'][:,columns].mean(0) for r in rows])
    y = np.concatenate([r['h'][:,0]-r['h'][:,0].mean() for r in rows])
    scale = np.maximum(x.std(0),1e-8)
    z = x/scale
    w = np.linalg.solve(z.T@z+.1*len(z)*np.eye(z.shape[1]),z.T@y)
    return w/scale


def run():
    root = audio.m.ROOT
    out = Path(tempfile.mkdtemp(prefix='learn-select-',dir=root))
    plan = dict(train_seed=182654,test_seed=632197,train_gaps=[40],test_gaps=[40,80],
                train_scenes=60,test_scenes_per_gap=60,primary='selected 10 Hz matches learned full vs existing adaptive magnitude verifier on disjoint test sources at 40 Hz',
                shift='80 Hz spacing, same test scenes otherwise; no adaptation',
                features='5 magnitude residual statistics, 6 pairwise endpoint distances, 4 amplitudes and 4 absolute slopes, sorted within each geometry group',
                learning='within-scene centered ridge regression on true matched counts from synthetic training labels, penalty 0.1; no tuning',
                control='errors only and geometry only; all selectors see same 25 hypotheses; 0 dB')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    trainfiles = []
    for name in ('manifest.json','manifest-followup.json'):
        trainfiles.extend(json.loads((study.field.DATA/name).read_text()))
    testfiles = json.loads((root/'floor-holdout-hghul_du/manifest.json').read_text())
    assert set(r['src_file'] for r in trainfiles).isdisjoint(r['src_file'] for r in testfiles)
    nets = []
    for i in range(3):
        with np.load(study.study.route.base.refine.div.SOURCE/f'{i}-image.npz') as f:
            nets.append(dict(f))
    _,grid,_ = audio.spectrogram(np.ones(audio.RATE))
    lookup = {tuple(c):i for i,c in enumerate(grid)}
    columns = dict(full=slice(None),errors=slice(0,5),geometry=slice(5,None))
    for phase,files in [('train',trainfiles),('test',testfiles)]:
        seed = plan[phase+'_seed']
        rows = []
        for i,r in enumerate(files):
            noise = study.field.recorded(study.field.DATA/r['filename'])
            for k in range(2):
                scene = 2*i+k
                for gap in plan[phase+'_gaps']:
                    x,_,start,end,sound = study.study.recording(seed,scene,gap,include_waveform=True)
                    mix = sound + noise*np.sqrt((sound@sound)/(noise@noise))
                    _,_,mag = audio.spectrogram(mix)
                    y = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
                    bank,idx = study.estimate(x[:192],y[:192],x[192:288],y[192:288],nets[scene%3],seed,scene,True)
                    xx = features(bank,x[192:288],y[192:288])
                    choices = dict(magnitude=idx)
                    if phase=='test':
                        for name,col in columns.items():
                            choices[name] = int(np.argmax(xx[:,col]@weights[name]))
                    hits = np.array([study.floor.pipeline.experiment.prior.precision.counts(p,start,end) for p in bank])
                    rows.append(dict(scene=scene,source=r['src_file'],gap=gap,x=xx,h=hits,choices=choices))
        if phase=='train':
            weights = {name:fit(rows,col) for name,col in columns.items()}
            np.savez(out/'weights.npz',**weights)
        (out/f'{phase}.json').write_text(json.dumps([dict(r,x=r['x'].tolist(),h=r['h'].tolist()) for r in rows]))
        print(phase,len(rows),out,flush=True)
        if phase=='test':
            for gap in plan['test_gaps']:
                g = [r for r in rows if r['gap']==gap]
                print(gap,{name:sum(r['h'][r['choices'][name],0] for r in g) for name in g[0]['choices']},flush=True)


if __name__=='__main__':
    run()
