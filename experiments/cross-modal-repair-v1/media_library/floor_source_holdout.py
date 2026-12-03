"""Prospective paired replication on unused original field recording IDs."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from . import floor_aware_proposals as floor

study = floor.study
audio = floor.audio
field = floor.pipeline.experiment.field


def sources():
    used = set()
    for manifest in ('manifest.json','manifest-followup.json'):
        previous = json.loads((field.DATA/manifest).read_text())
        used.update(r['src_file'] for r in previous)
    prefix = previous[0]['url'].rsplit('/',1)[0]
    with (field.DATA/'esc50.csv').open() as f:
        metadata = list(csv.DictReader(f))
    selected = []
    for category in ('rain','sea_waves','crackling_fire'):
        for fold_id in range(1,6):
            for _ in range(2):
                row = next(r for r in metadata if r['category']==category and r['fold']==str(fold_id)
                           and r['esc10']=='True' and r['src_file'] not in used)
                used.add(row['src_file'])
                selected.append(dict(row,url=prefix+'/'+row['filename']))
    return selected


def estimate(train,y,valid,target,net,seed,scene,adaptive):
    p = np.empty((0,3))
    for slot in range(5):
        if adaptive:
            power = np.maximum(y*y-study.route.fit.predict(train,p,'rss')**2,0)
            fit_y = np.sqrt(np.maximum(y*y-floor.floor_power(train,power,train),0))
        else:
            fit_y = y
        if slot<4:
            p = study.repair.extend(train,fit_y,p,net,seed,scene,slot)
    bank = list(study.candidates(p,train,fit_y,False))
    bg = floor.floor_power(train,power,valid) if adaptive else 0
    pred = np.array([study.route.fit.predict(valid,c,'rss') for c in bank])
    scores = np.mean((np.sqrt(pred**2+bg)-target)**2,axis=1)
    return bank,int(np.argmin(scores))


def run():
    out = Path(tempfile.mkdtemp(prefix='floor-holdout-',dir=audio.m.ROOT))
    files = sources()
    plan = dict(seed=510867,sources=files,mixtures_per_clip=2,primary='per-source paired difference in selected 10 Hz matches; report aggregate, source wins/ties/losses and source-level bootstrap interval',
                design='first two unused original source IDs in each category and fold; middle second; omit exact-silent crops and report; no replacement. Frozen baseline and adaptive estimator, 0 dB, 40 Hz gap, four supplied tracks.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets = []
    for i in range(3):
        with np.load(study.route.base.refine.div.SOURCE/f'{i}-image.npz') as f:
            nets.append(dict(f))
    _,grid,_ = audio.spectrogram(np.ones(audio.RATE))
    lookup = {tuple(c):i for i,c in enumerate(grid)}
    rows = []
    for i,r in enumerate(files):
        path = field.DATA/r['filename']
        if not path.exists():
            tmp = path.with_suffix('.part')
            subprocess.run(['curl','--fail','--silent','--show-error','--location','--retry','3',r['url'],'-o',str(tmp)],check=True)
            tmp.replace(path)
        noise = field.recorded(path)
        r['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        r['silent'] = not bool(noise@noise)
        if r['silent']:
            continue
        for k in range(2):
            scene = 2*i+k
            x,_,start,end,sound = study.recording(plan['seed'],scene,40,include_waveform=True)
            mixture = sound+noise*np.sqrt((sound@sound)/(noise@noise))
            _,_,mag = audio.spectrogram(mixture)
            y = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
            for adaptive in (False,True):
                bank,idx = estimate(x[:192],y[:192],x[192:288],y[192:288],nets[scene%3],plan['seed'],scene,adaptive)
                hits = [floor.pipeline.experiment.prior.precision.counts(c,start,end) for c in bank]
                rows.append(dict(scene=scene,source=r['src_file'],category=r['category'],adaptive=adaptive,idx=idx,hits=hits))
        (out/'results.json').write_text(json.dumps(rows))
    (out/'manifest.json').write_text(json.dumps(files,indent=2))
    print(out, len(rows),flush=True)


if __name__=='__main__':
    run()
