"""Choose among frozen track repairs using phase-sensitive samples of their mixture."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np

from . import audit_split_precision as precision

study = precision.study
audio = study.route.audio


def waveform_error(indices, samples, tracks):
    t = indices[:,None] / audio.RATE
    start = audio.LOW + audio.BAND*tracks[:,0]
    slope = audio.BAND*(tracks[:,1]-tracks[:,0])
    phase = 2*np.pi*(start*t + slope*t*t/2)
    design = np.column_stack((np.cos(phase),np.sin(phase)))
    train = np.arange(len(indices))%3 != 1
    weights = np.linalg.lstsq(design[train],samples[indices[train]],rcond=1e-8)[0]
    return float(np.mean((design[~train]@weights-samples[indices[~train]])**2))


def run(spread=False):
    out = Path(tempfile.mkdtemp(prefix='waveform-selection-',dir=audio.m.ROOT))
    plan = dict(seed=395172,scenes=48,gaps=[40,140],fit=192,selection=96,
                arms=['magnitude','one excerpt','three excerpts shared phase','three excerpts local phase'],
                primary='total 10 Hz matches at 40 Hz separation, three excerpts local phase vs magnitude',
                method='same original and 24 one-sided split candidates for all arms. For waveform selection fit eight linear quadrature coefficients using two of every three samples and score on remaining third. Local phase fits coefficients separately per excerpt.',
                controls='96 PCM samples per waveform arm; indices centered in one 96-sample excerpt or three 32-sample excerpts at 15%,50%,85% of the recording; float PCM and quantized STFT magnitudes have different information content')
    if spread:
        plan['sampling_variant'] = 'paired sparse control, same seed and candidates. Draw the same number of samples without replacement from windows eight times as wide, then sort by time. Fixed sampling seed 55874.'
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets = []
    for k in range(3):
        with np.load(study.route.base.refine.div.SOURCE/f'{k}-image.npz') as f:
            nets.append(dict(f))
    center = np.arange(96) + audio.RATE//2 - 48
    blocks = [np.arange(32)+int(frac*audio.RATE)-16 for frac in (.15,.5,.85)]
    if spread:
        rng = np.random.default_rng(55874)
        center = np.sort(rng.choice(768,96,replace=False)) + audio.RATE//2-384
        blocks = [np.sort(rng.choice(256,32,replace=False))+int(frac*audio.RATE)-128 for frac in (.15,.5,.85)]
    scattered = np.concatenate(blocks)
    rows = []
    for scene in range(plan['scenes']):
        for gap in plan['gaps']:
            x,y,start,end,sound = study.recording(plan['seed'],scene,gap,include_waveform=True)
            base = study.repair.build(x[:192],y[:192],nets[scene%3],plan['seed'],scene)
            proposals = list(study.candidates(base,x[:192],y[:192],False))
            scores = []
            for p in proposals:
                scores.append([study.repair.mse(x[192:288],y[192:288],p),waveform_error(center,sound,p),
                               waveform_error(scattered,sound,p),np.mean([waveform_error(b,sound,p) for b in blocks])])
            choices = np.argmin(scores,axis=0)
            hits = [precision.counts(p,start,end) for p in proposals]
            rows.append(dict(scene=scene,gap=gap,choices=choices.tolist(),hits=hits,scores=scores))
    (out/'results.json').write_text(json.dumps(rows))
    for gap in plan['gaps']:
        group = [r for r in rows if r['gap']==gap]
        for i,arm in enumerate(plan['arms']):
            print(gap,arm,np.sum([r['hits'][r['choices'][i]] for r in group],axis=0))
    print(out)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--spread",action="store_true")
    run(parser.parse_args().spread)
