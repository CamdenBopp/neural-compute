"""Estimate a frequency-dependent background as sweep tracks are added."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import noisy_track_pipeline as pipeline

study = pipeline.study
audio = pipeline.audio


def floor_power(x, power, query):
    centers = (np.arange(8)+.5)/8
    bins = np.minimum((8*x[:,1]).astype(int),7)
    global_floor = np.median(power)
    levels = []
    for i in range(8):
        values = power[bins==i]
        levels.append((len(values)*np.median(values)+4*global_floor)/(len(values)+4)
                      if len(values) else global_floor)
    return np.interp(query[:,1],centers,levels)


def run():
    out = Path(tempfile.mkdtemp(prefix='floor-proposals-',dir=audio.m.ROOT))
    previous = audio.m.ROOT/'noisy-pipeline-umsox0tz'
    cohorts = json.loads((previous/'protocol.json').read_text())['cohorts']
    plan = dict(cohorts=cohorts,snr_db=0,primary='10 Hz best obtainable and selected with floor restored, adaptive floor vs prior floor-free pipeline in each cohort',
                ablation='fixed background estimated before first track; adaptive re-estimates before each of four growth steps and once before split repairs',
                method='eight frequency bins of median positive-part residual power shrunk by four global median pseudo-observations. Subtract in power; restore final estimated floor for validation.',
                controls='same signal mixtures, proposal seeds, coordinates, four known tracks and 25 candidates. Historical matched floor-free results reused.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    old = {(r['cohort'],r['scene']):r for r in json.loads((previous/'results.json').read_text()) if r['bank']=='noisy'}
    nets = []
    for k in range(3):
        with np.load(study.route.base.refine.div.SOURCE/f'{k}-image.npz') as f:
            nets.append(dict(f))
    _,grid,_ = audio.spectrogram(np.ones(audio.RATE))
    lookup = {tuple(c):i for i,c in enumerate(grid)}
    rows = []
    for cohort,seed,num,manifest in cohorts:
        files = json.loads((pipeline.experiment.field.DATA/manifest).read_text())
        sounds = [pipeline.experiment.field.recorded(pipeline.experiment.field.DATA/r['filename']) for r in files]
        for scene in range(num):
            x,_,start,end,sound = study.recording(seed,scene,40,include_waveform=True)
            noise = sounds[scene%len(files)]
            mixed = sound+noise*np.sqrt((sound@sound)/(noise@noise))
            _,_,mag = audio.spectrogram(mixed)
            values = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
            train,valid = x[:192],x[192:288]
            y,target = values[:192],values[192:288]
            for arm in ('fixed','adaptive'):
                p = np.empty((0,3))
                residual = y*y
                for slot in range(5):
                    if slot and arm=='adaptive':
                        estimated = study.route.fit.predict(train,p,'rss')
                        residual = np.maximum(y*y-estimated**2,0)
                    fit_y = np.sqrt(np.maximum(y*y-floor_power(train,residual,train),0))
                    if slot<4:
                        p = study.repair.extend(train,fit_y,p,nets[scene%3],seed,scene,slot)
                bank = list(study.candidates(p,train,fit_y,False))
                floor = floor_power(train,residual,valid)
                preds = np.array([study.route.fit.predict(valid,b,'rss') for b in bank])
                raw = int(np.argmin(np.mean((preds-target)**2,axis=1)))
                restored = int(np.argmin(np.mean((np.sqrt(preds**2+floor)-target)**2,axis=1)))
                hits = [pipeline.experiment.prior.precision.counts(b,start,end) for b in bank]
                ref = old[cohort,scene]
                assert ref['clip']==files[scene%len(files)]['filename']
                rows.append(dict(cohort=cohort,scene=scene,arm=arm,hits=hits,raw=raw,restored=restored,
                                 baseline=ref['hits'][ref['choices']['noisy']],baseline_ceiling=max(h[0] for h in ref['hits'])))
        (out/'results.json').write_text(json.dumps(rows))
        for arm in ('fixed','adaptive'):
            g=[r for r in rows if (r['cohort'],r['arm'])==(cohort,arm)]
            print(cohort,arm,'raw restored ceiling',sum(r['hits'][r['raw']][0] for r in g),
                  sum(r['hits'][r['restored']][0] for r in g),sum(max(h[0] for h in r['hits']) for r in g),flush=True)
    print(out)


if __name__=='__main__':
    run()
