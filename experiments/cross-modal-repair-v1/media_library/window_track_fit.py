"""Fit chirp tracks with a known analysis window and sparse spectrogram measurements."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import acoustic_profile_transfer as audio

# Tabulate the normalized magnitude response using only the supplied analysis window.
FFT_SIZE=65536
WINDOW_RESPONSE=abs(np.fft.rfft(np.hanning(audio.WINDOW),n=FFT_SIZE))
WINDOW_RESPONSE/=WINDOW_RESPONSE[0]
FREQ=np.fft.rfftfreq(FFT_SIZE,1/audio.RATE)


def fields(x,p):
    starts,ends,amps=p.T
    delta=audio.BAND*abs(x[:,1:]-((1-x[:,:1])*starts+x[:,:1]*ends))
    return amps*np.interp(delta,FREQ,WINDOW_RESPONSE)


def predict(x,p,op):
    v=fields(x,p)
    return v.max(1) if op=='max' else np.sqrt((v*v).sum(1))


def tune(x,y,p,op):
    p=p.copy()
    for _ in range(50):
        pred=predict(x,p,op)
        residual=y-pred
        cols=[]
        for j in range(p.size):
            trial=p.copy();trial.flat[j]+=1e-5
            cols.append((predict(x,trial,op)-pred)/1e-5)
        step=np.linalg.lstsq(np.column_stack(cols),residual,rcond=1e-6)[0].reshape(p.shape)
        for scale in (1,.5,.25,.125,.0625,.03125):
            trial=np.clip(p+scale*step,[-.2,-.2,.001],[1.2,1.2,1.5])
            if np.mean((y-predict(x,trial,op))**2)<np.mean(residual**2)*(1-1e-9):
                p=trial
                break
        else:
            break
    return p


def errors(p,start,end):
    t=np.linspace(0,1,101)
    pred=audio.LOW+audio.BAND*(p[:,0,None]*(1-t)+p[:,1,None]*t)
    actual=start[:,None]*(1-t)+end[:,None]*t
    cost=abs(pred[:,None]-actual[None,:]).mean(2)
    ix=min(audio.itertools.permutations(range(4)),key=lambda order:cost[np.arange(4),order].sum())
    return cost[np.arange(4),ix]


def from_visual(v):
    c,_,d,amp,*_=v.T
    d=np.maximum(1e-6,d)
    return np.clip(np.column_stack([c/d,(c-1+d)/d,amp]),[-.2,-.2,.001],[1.2,1.2,1.5])


def run(seed=324168):
    out=Path(tempfile.mkdtemp(prefix='window-tracks-',dir=audio.m.ROOT))
    plan=dict(seed=seed,tasks=64,observations=192,proposals=32,
              primary='uniquely assigned tracks with mean error <=25 Hz, same visual starting fit; window RSS vs original image profile',
              arms=['image','window max','window RSS','known tracks RSS'],
              diagnostic='true endpoints only for last arm; fixed stationary Hann magnitude template at each frame, RSS neglects coherent interference',
              test='unqueried spectrogram pixels; 101 pitch samples per track')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with np.load(audio.m.ROOT/'experience-pairs-t5vu832c'/'without-score.npz') as f:
        net=dict(f)
    rows=[]
    for task in range(64):
        rng=np.random.default_rng([seed,task])
        start=audio.LOW+audio.BAND*rng.uniform(.4,.94,4)
        end=start-audio.BAND*rng.uniform(.06,.38,4)
        amps=rng.uniform(.45,1,4)
        _,xy,spec=audio.capture(start,end,amps,rng.uniform(0,2*np.pi,4))
        ids=rng.choice(len(xy),192,replace=False)
        test=np.ones(len(xy),bool);test[ids]=False
        x=xy[ids];y=np.rint(spec[ids]*255)/255
        visual=np.empty((0,6))
        for slot in range(4):
            visual=audio.exp.grow(x,y,visual,np.random.default_rng([91852,task,slot]),32,'frozen visual',net,4)
        visual=audio.m.tune(x,y,visual,True)
        for arm in plan['arms']:
            if arm=='image':
                pitch=audio.pitch_errors(visual,start,end)
                predicted=audio.m.pred(xy[test],visual)
            else:
                init=from_visual(visual)
                if arm=='known tracks RSS':
                    init=np.column_stack([(start-audio.LOW)/audio.BAND,(end-audio.LOW)/audio.BAND,amps/amps.max()])
                op='max' if arm=='window max' else 'rss'
                p=tune(x,y,init,op)
                pitch=errors(p,start,end)
                predicted=predict(xy[test],p,op)
            rows.append(dict(task=task,arm=arm,recovered=int(sum(pitch<=25)),mae=float(pitch.mean()),
                             rmse=float(np.mean((predicted-spec[test])**2)**.5)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for arm in plan['arms']:
        g=[r for r in rows if r['arm']==arm]
        print(arm,sum(r['recovered'] for r in g),round(np.median([r['mae'] for r in g]),2),round(np.mean([r['rmse'] for r in g]),4))


if __name__=='__main__':
    run()
