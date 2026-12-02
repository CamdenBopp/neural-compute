"""Cross clean and noisy proposal generation with clean and noisy verification."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import noisy_waveform_verifier as experiment

study = experiment.study
audio = experiment.audio


def run():
    out = Path(tempfile.mkdtemp(prefix='noisy-pipeline-',dir=audio.m.ROOT))
    cohorts = [('replay',873690,60,'manifest-followup.json'),('replication',185762,30,'manifest.json')]
    plan = dict(cohorts=cohorts,snr_db=0,gap_hz=40,fit=192,verify=96,
                primary='fully noisy pipeline vs clean pipeline, 10 Hz one-to-one matches on replay then distinct-source replication',
                diagnostics='cross both candidate banks with both verification channels; score noisy initial fit and per-recording best obtainable candidate',
                gain='main selection uses independently peak-normalized magnitude MSE. Diagnostic allows one nonnegative validation-fitted scalar per candidate.',
                constraints='four supplied linear sweeps, 24 one-sided split repairs and original, same coordinates across arms')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets = []
    for k in range(3):
        with np.load(study.route.base.refine.div.SOURCE/f'{k}-image.npz') as f:
            nets.append(dict(f))
    _,grid,_ = audio.spectrogram(np.ones(audio.RATE))
    lookup = {tuple(c):i for i,c in enumerate(grid)}
    old = json.loads((audio.m.ROOT/'noisy-verifier-fn0_l_jb/results.json').read_text())
    reference = {(r['scene'],r['snr']):r for r in old}
    rows = []
    for cohort,seed,num,manifest in cohorts:
        files = json.loads((experiment.field.DATA/manifest).read_text())
        sounds = [experiment.field.recorded(experiment.field.DATA/r['filename']) for r in files]
        for scene in range(num):
            x,clean,start,end,sound = study.recording(seed,scene,40,include_waveform=True)
            noise = sounds[scene%len(files)]
            mixture = sound + noise*np.sqrt((sound@sound)/(noise@noise))
            _,_,mag = audio.spectrogram(mixture)
            noisy = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
            for bank_name,fit_y in [('clean',clean),('noisy',noisy)]:
                base = study.repair.build(x[:192],fit_y[:192],nets[scene%3],seed,scene)
                bank = list(study.candidates(base,x[:192],fit_y[:192],False))
                hits = [experiment.prior.precision.counts(p,start,end) for p in bank]
                pred = np.array([study.route.fit.predict(x[192:288],p,'rss') for p in bank])
                choices = {}
                for mode,target in [('clean',clean[192:288]),('noisy',noisy[192:288])]:
                    loss = np.mean((pred-target)**2,axis=1)
                    gain = (pred@target)/np.maximum(np.sum(pred**2,axis=1),1e-12)
                    scaled_loss = np.mean((gain[:,None]*pred-target)**2,axis=1)
                    choices[mode] = int(np.argmin(loss))
                    choices[mode+' gain'] = int(np.argmin(scaled_loss))
                    if cohort=='replay' and bank_name=='clean':
                        ref = reference[scene,'clean' if mode=='clean' else 0]
                        assert ref['hits']==hits and ref['choices'][0]==choices[mode]
                rows.append(dict(cohort=cohort,scene=scene,clip=files[scene%len(files)]['filename'],
                                 bank=bank_name,hits=hits,choices=choices))
        (out/'results.json').write_text(json.dumps(rows))
        for bank_name in ('clean','noisy'):
            g = [r for r in rows if r['cohort']==cohort and r['bank']==bank_name]
            print(cohort,bank_name,'original',sum(r['hits'][0][0] for r in g),
                  {k:sum(r['hits'][r['choices'][k]][0] for r in g) for k in g[0]['choices']},
                  'ceiling',sum(max(h[0] for h in r['hits']) for r in g),flush=True)
    print(out)


if __name__=='__main__':
    run()
