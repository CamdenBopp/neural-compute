"""Freeze the one-check routing policy across paired foreground families."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np

from . import one_check_localization as router
from . import nonlinear_phase_transfer as signal

ROOT=router.ROOT
FEATURES=router.prior.prior
CHECKPOINT=ROOT/'one-check-localization-lrt4_oea/weights.npz'
SEEDS=(852301,852302)
COHORTS={'environmental':'nomination-holdout-eeq6qh14','shifted':'repair-category-shift-e3un_esn'}


def evaluate(job,seeds=SEEDS):
    cohort,index,record,*extras=job
    rep=signal.study.rep
    noise=rep.rank.study.field.recorded(rep.data/record['filename'])
    nets=rep.prior.query.replicate.checkpoints()
    with np.load(CHECKPOINT) as w:
        models={k:w[k]/w['scale'] for k in ('trained','shuffled')}
    profile=FEATURES.study.lessons()[1]['visual']
    times=FEATURES.TIMES
    audio=signal.audio
    waveform_t=np.arange(audio.RATE)/audio.RATE
    _,coords,_=audio.spectrogram(np.ones(audio.RATE))
    lookup={tuple(c):i for i,c in enumerate(coords)}
    ts=np.unique(coords[:,0])
    fs=audio.LOW+audio.BAND*np.unique(coords[:,1])
    hi=np.searchsorted(ts,times)
    weight=((times-ts[hi-1])/(ts[hi]-ts[hi-1]))[:,None]
    rows=[]
    for s,seed in enumerate(seeds):
        for j,(layout,gaps) in enumerate(rep.prior.query.layouts.items()):
            scene=3*index+j
            x,_,start,end=rep.rank.study.study.recording(seed,scene,40,pair_gaps=gaps)
            rng=np.random.default_rng([seed,scene,143])
            angles=rng.uniform(0,2*np.pi,(4,1))
            amplitudes=rng.uniform(.5,1,(4,1))
            bends=rng.permutation([-32.,-32.,32.,32.])
            pauses=rng.permutation([.125,.375,.625,.875])
            for kind in signal.KINDS:
                _,cycles,env=signal.signal_state(waveform_t,start,end,bends,pauses,kind)
                sound=(amplitudes*env*np.sin(2*np.pi*cycles+angles)).sum(0)
                mixture=sound+noise*np.sqrt((sound@sound)/(noise@noise))
                _,_,mag=audio.spectrogram(mixture)
                y=np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
                p=rep.rank.study.study.repair.build(x[:192],y[:192],nets[(index+s+j)%3],seed,scene)
                ends=audio.LOW+audio.BAND*p[:,:2]
                spec=mag.reshape(len(ts),len(fs))
                slices=spec[hi-1]*(1-weight)+spec[hi]*weight
                obs=[]
                for path in ends[:,:1]+np.diff(ends)*times:
                    pixels=np.array([np.interp(c+FEATURES.OFFSETS,fs,row) for c,row in zip(path,slices,strict=True)])
                    obs.append(FEATURES.evidence(np.rint(255*pixels)/255))
                obs=np.array(obs)
                visual=np.array([FEATURES.classify(o,router.classifier()) for o in obs])
                truth,_,amp=signal.signal_state(np.linspace(0,1,101),start,end,bends,pauses,kind)
                r=router.compare(ends,obs,visual,truth,profile,mixture,active_times=amp>.5)
                feat=np.array(r['x'])
                g=np.array(r['gain'])
                scores={k:feat@v for k,v in models.items()}
                scores.update(visual=feat[:,0],template=feat[:,1],oracle=g[:,0])
                selected={k:g[v.argmax()].tolist() for k,v in scores.items()}
                selected['uniform']=g.mean(0).tolist()
                diagnostic={}
                if extras:
                    diagnostic=extras[0](ends,obs,truth,amp>.5,profile,mixture,r)
                rows.append(dict(**diagnostic,cohort=cohort,source=record['src_file'],seed=seed,kind=kind,layout=layout,
                                 base=r['base'],selected=selected,features=r['x'],potential_gains=r['gain']))
    return rows


def run(diagnose=None,seeds=SEEDS):
    out=Path(tempfile.mkdtemp(prefix='one-check-family-shift-',dir=ROOT))
    plan=dict(cohorts=COHORTS,seeds=seeds,weights_sha256=hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest(),
              primary='Trained vs exact uniform owner at 10 Hz in each curved and interrupted cohort; paired linear control. Compare template, visual margin, shuffled training labels and best possible owner. 25 Hz secondary.',
              design='Same 4 underlying tracks, noise clip, 0 dB RMS ratio, sampling coordinates and frozen checkpoint rotation across conditions. Curvature +/-32 Hz at midpoint or one separate 170 ms pause per track. Score on active times. Raw pre-verification features choose one owner; unchanged visual action rule and phase guard.')
    if diagnose is not None:
        plan['diagnostic']=diagnose.__doc__
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    jobs=[]
    for cohort,dirname in COHORTS.items():
        files=json.loads((ROOT/dirname/'manifest.json').read_text())
        jobs.extend((cohort,i,r) if diagnose is None else (cohort,i,r,diagnose) for i,r in enumerate(files) if not r['silent'])
    assert len({r['src_file'] for _,_,r,*_ in jobs})==len(jobs)==45
    with ProcessPoolExecutor(max_workers=4) as workers:
        rows=[r for batch in workers.map(partial(evaluate,seeds=seeds),jobs) for r in batch]
    assert len(rows)==len({(r['source'],r['seed'],r['layout'],r['kind']) for r in rows})==810
    (out/'results.json').write_text(json.dumps(rows))
    summary={}
    for cohort in COHORTS:
        summary[cohort]={}
        for kind in signal.KINDS:
            group=[r for r in rows if r['cohort']==cohort and r['kind']==kind]
            total=np.sum([r['base'] for r in group],axis=0)
            arms={k:(total+np.sum([r['selected'][k] for r in group],axis=0)).tolist() for k in group[0]['selected']}
            arms['untouched']=total.tolist()
            summary[cohort][kind]=arms
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out,summary)
    return out


if __name__=='__main__':
    run()
