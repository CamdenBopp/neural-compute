"""Frozen visual proposal policies on magnitudes measured from mixed acoustic chirps."""
import itertools
import json
import tempfile
import wave
from pathlib import Path

import numpy as np

from . import experience_pair_training as exp

m=exp.m
RATE=8000
LOW=500
BAND=1000
WINDOW=192
FFT=1024
HOP=32


def capture(start,end,amps,phases,normalize=True):
    t=np.arange(RATE)/RATE
    phase=start[:,None]*t+(end-start)[:,None]*t*t/2
    sound=(amps[:,None]*np.sin(2*np.pi*phase+phases[:,None])).sum(0)
    return spectrogram(sound,normalize)


def spectrogram(sound,normalize=True):
    frames=np.lib.stride_tricks.sliding_window_view(sound,WINDOW)[::HOP]
    bins=np.fft.rfftfreq(FFT,1/RATE)
    keep=(bins>=LOW)&(bins<=LOW+BAND)
    spec=abs(np.fft.rfft(frames*np.hanning(WINDOW),n=FFT,axis=1)[:,keep])
    times=(np.arange(len(frames))*HOP+(WINDOW-1)/2)/RATE
    tt,ff=np.meshgrid(times,(bins[keep]-LOW)/BAND,indexing='ij')
    return sound,np.column_stack([tt.ravel(),ff.ravel()]),(spec/spec.max() if normalize else spec).ravel()


def pitch_errors(params,start,end):
    times=np.linspace(0,1,101)
    c,_,d,*_=params.T
    pred=LOW+BAND*(c[:,None]-(1-d[:,None])*times)/np.maximum(d[:,None],1e-6)
    pred=np.clip(pred,LOW-BAND,LOW+2*BAND)
    truth=start[:,None]+(end-start)[:,None]*times
    costs=abs(pred[:,None]-truth[None,:]).mean(2)
    order=min(itertools.permutations(range(4)),key=lambda p:costs[np.arange(4),p].sum())
    return costs[np.arange(4),order]


def listening_example(out,rows):
    example=next(r for r in rows if r['task']==0 and r['cohort']=='mixed audio magnitude'
                 and r['policy']=='frozen visual')
    c,_,d,amp,*_=np.array(example['params']).T
    t=np.arange(RATE)/RATE
    starts=LOW+BAND*c/np.maximum(d,1e-6)
    slopes=-BAND*(1-d)/np.maximum(d,1e-6)
    freq=starts[:,None]+slopes[:,None]*t
    phase=starts[:,None]*t+.5*slopes[:,None]*t**2
    audible=(freq>=LOW)&(freq<=LOW+BAND)
    waveforms=np.sin(2*np.pi*phase)*amp[:,None]*audible
    sound=waveforms.sum(0)
    with wave.open(str(out/'example-estimated-tracks.wav'),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE','not compressed'))
        f.writeframes(np.rint(sound/max(abs(sound).max(),1e-9)*16000).astype('<i2').tobytes())


def run(seed=396318,count=48):
    out=Path(tempfile.mkdtemp(prefix='acoustic-ridges-',dir=m.ROOT))
    source=exp.m.ROOT/'experience-pairs-t5vu832c'/'without-score.npz'
    plan=dict(seed=seed,tasks=count,checkpoint=str(source.relative_to(m.ROOT)),budgets=[32],observations=192,
              source='four constant-amplitude descending linear frequency sweeps with independent phase, one second at 8000 Hz',
              band_hz=[LOW,LOW+BAND],window=WINDOW,hop=HOP,fft=FFT,
              cohorts=['matched ideal image','mixed audio magnitude'],policies=['uniform','heuristic','frozen visual'],
              metrics='primary mean number of four uniquely matched tracks with mean absolute pitch error <=25 Hz; secondary median scene pitch MAE and withheld magnitude RMSE',
              selector='supplied time and frequency coordinates, normalized Hann STFT, four-component max fitter; frozen concentration 4 for neural ranker')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with np.load(source) as f:
        net=dict(f)
    rows=[]
    for task in range(count):
        rng=np.random.default_rng([seed,task])
        start=LOW+BAND*rng.uniform(.4,.94,4)
        end=start-BAND*rng.uniform(.06,.38,4)
        amps=rng.uniform(.45,1,4)
        ph=rng.uniform(0,2*np.pi,4)
        sound,coords,spec=capture(start,end,amps,ph)
        slope=(start-end)/BAND
        d=1/(1+slope)
        units=np.column_stack([d*(start-LOW)/BAND,.065*d,d,amps/amps.max(),np.ones((4,2))])
        ideal=m.pred(coords,units)
        ids=rng.choice(len(coords),192,replace=False)
        held=np.ones(len(coords),bool)
        held[ids]=False
        if task==0:
            with wave.open(str(out/'example-input.wav'),'wb') as f:
                f.setparams((1,2,RATE,0,'NONE','not compressed'))
                f.writeframes(np.rint(sound/max(abs(sound))*16000).astype('<i2').tobytes())
        for cohort,target in zip(plan['cohorts'],[ideal,spec]):
            x=coords[ids]
            y=np.rint(target[ids]*255)/255
            for policy in plan['policies']:
                params=np.empty((0,6))
                for slot in range(4):
                    srng=np.random.default_rng([91852,task,slot])
                    learned=policy=='frozen visual'
                    params=exp.grow(x,y,params,srng,32,policy,net if learned else None,4 if learned else 1)
                params=m.tune(x,y,params,True)
                err=m.pred(coords[held],params)-target[held]
                pitch=pitch_errors(params,start,end)
                rows.append(dict(task=task,cohort=cohort,policy=policy,recovered=int(sum(pitch<=25)),
                                 mae=float(pitch.mean()),rmse=float(np.mean(err**2)**.5),pitch_errors=pitch.tolist(),
                                 params=params.tolist()))
    (out/'results.json').write_text(json.dumps(rows))
    listening_example(out,rows)
    print(out)
    for cohort in plan['cohorts']:
        for policy in plan['policies']:
            g=[r for r in rows if (r['cohort'],r['policy'])==(cohort,policy)]
            print(cohort,policy,sum(r['recovered'] for r in g),round(np.median([r['mae'] for r in g]),2),
                  round(np.mean([r['rmse'] for r in g]),4))


if __name__=='__main__':
    run()
