"""Stress frozen repair hypotheses with field noise on the verification channel."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import field_noise_tracks as field
from . import waveform_repair_selection as prior

study = prior.study
audio = prior.audio


def local_scores(frames, sound, tracks):
    scores = []
    for ids in frames:
        t = ids[:,None]/audio.RATE
        phase = 2*np.pi*((audio.LOW+audio.BAND*tracks[:,0])*t+
                         audio.BAND*(tracks[:,1]-tracks[:,0])*t*t/2)
        matrix = np.column_stack((np.sin(phase),np.cos(phase)))
        fit = np.arange(len(ids))%3 != 1
        a = matrix[fit]
        target = sound[ids[fit]]
        w = np.linalg.lstsq(a,target,rcond=1e-8)[0]
        ridge = np.linalg.solve(a.T@a + .01*len(a)*np.eye(a.shape[1]),a.T@target)
        pred = matrix[~fit]@np.column_stack((w,ridge))
        scores.append(np.mean((pred-sound[ids[~fit],None])**2,axis=0))
    return np.mean(scores,axis=0)


def run():
    out = Path(tempfile.mkdtemp(prefix='noisy-verifier-',dir=audio.m.ROOT))
    plan = dict(seed=873690,scenes=60,gap=40,field_manifest='manifest-followup.json',
                snr=['clean',20,0],primary='10 Hz matched tracks at 0 dB, contiguous local waveform score vs noisy magnitude MSE',
                controls='clean candidate bank; paired noisy measurements for all selectors. Three excerpts of 32 indices each; wider arm samples sparsely from 256. Ridge constant 0.01 per fit sample fixed in advance.',
                arms=['magnitude','local','local ridge','sparse local','sparse local ridge'],
                magnitude_scale='per-recording full spectrum peak normalization per prior benchmark',
                unit='one fresh four-sweep scene per row; 15 distinct source clips reused four times')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    manifest = json.loads((field.DATA/plan['field_manifest']).read_text())
    noise = [field.recorded(field.DATA/r['filename']) for r in manifest]
    noise = [n/np.mean(n*n)**.5 for n in noise]
    nets = []
    for k in range(3):
        with np.load(study.route.base.refine.div.SOURCE/f'{k}-image.npz') as f:
            nets.append(dict(f))
    rng = np.random.default_rng(55874)
    rng.choice(768,96,replace=False)  # Match the earlier sparse protocol's RNG state.
    blocks = [np.arange(-16,16)+c for c in (1200,4000,6800)]
    wide = [np.sort(rng.choice(256,32,replace=False))-128+c for c in (1200,4000,6800)]
    _,grid,_ = audio.spectrogram(np.ones(audio.RATE))
    lookup = {tuple(coord):i for i,coord in enumerate(grid)}
    rows = []
    for scene in range(plan['scenes']):
        x,y,start,end,sound = study.recording(plan['seed'],scene,40,include_waveform=True)
        base = study.repair.build(x[:192],y[:192],nets[scene%3],plan['seed'],scene)
        bank = list(study.candidates(base,x[:192],y[:192],False))
        hits = [prior.precision.counts(p,start,end) for p in bank]
        ids = [lookup[tuple(coord)] for coord in x[192:288]]
        for level in plan['snr']:
            observed = sound if level=='clean' else sound+noise[scene%len(noise)]*np.mean(sound**2)**.5*10**(-level/20)
            _,_,mag = audio.spectrogram(observed)
            values = np.rint(255*mag[ids])/255
            if level=='clean':
                np.testing.assert_array_equal(values,y[192:288])
            scores = [[study.repair.mse(x[192:288],values,p),*local_scores(blocks,observed,p),
                       *local_scores(wide,observed,p)] for p in bank]
            choices = np.argmin(scores,axis=0)
            rows.append(dict(scene=scene,clip=manifest[scene%len(noise)]['filename'],snr=level,
                             hits=hits,choices=choices.tolist(),scores=scores))
    (out/'results.json').write_text(json.dumps(rows))
    for level in plan['snr']:
        sub = [r for r in rows if r['snr']==level]
        print(level,[np.sum([r['hits'][r['choices'][j]] for r in sub],axis=0).tolist() for j in range(5)])
    print(out)


if __name__=='__main__':
    run()
