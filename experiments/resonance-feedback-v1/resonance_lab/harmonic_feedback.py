"""Recover formants from sparse voiced harmonics once broadband excitation is removed."""
import argparse
from pathlib import Path

import mlx.core as mx
import numpy as np
from scipy.optimize import least_squares

from .experiment import (FREQ, OBS, analyzer, compressed, denormalize, draw, infer, normalize, plant,
                         save, spectrum, teacher_shape, train)
from .operator import PLANT_HIGH, PLANT_LOW, Renderer


def from_harmonics(waves):
    pitches,_ = spectrum(waves)
    spectrum_magnitude=np.abs(np.fft.rfft(waves,axis=-1)[:,1:-1])
    envelopes,data=[],[]
    for row,pitch in zip(spectrum_magnitude,pitches):
        use = FREQ%pitch==0
        freq=FREQ[use]
        weights=row[use]*np.sqrt(freq/pitch)
        weights/=max(weights.mean(),1e-8)
        envelopes.append(np.interp(FREQ,freq,weights))
        data.append((freq,weights))
    return np.asarray(envelopes),data


def sparse_fit(data):
    estimates=[]
    for freq,amps in data:
        inside=(freq>=200)&(freq<=3650)
        probe,y=freq[inside],amps[inside]
        logged=np.log(np.maximum(y,1e-8))
        logged-=logged.mean()
        guesses=np.interp(FREQ,probe,y)
        center=[FREQ[zone][np.argmax(guesses[zone])] for zone in OBS]
        initial=np.clip(np.r_[center,180,180,180],PLANT_LOW+1,PLANT_HIGH-1)
        def residual(p):
            pred=np.log(teacher_shape(p,probe))
            return pred-pred.mean()-logged
        estimated=least_squares(residual,initial,bounds=(PLANT_LOW,PLANT_HIGH),max_nfev=34)
        estimates.append(estimated.x)
    return np.asarray(estimates)


def run(root):
    outcome=[]
    for directory in sorted(root.glob("feedback-seed-*")):
        seed=int(directory.name.rsplit("-",1)[1])
        mx.random.seed(seed+209)
        rng=np.random.default_rng(seed+209)
        render=Renderer(directory/"resonance.safetensors",phase_seed=seed)
        reg,training_pitch=draw(rng,1800)
        actual=plant(reg,rng.uniform(-.24,.24,size=reg.shape))
        envelopes,_=from_harmonics(render.audio(actual,training_pitch,breath=0))
        net=analyzer()
        train(net,compressed(envelopes),normalize(actual),2000)
        net.save_weights(str(directory/"sparse-analyzer.safetensors"))
        results={}
        for group,options in (("heldout_combination",{"held":True}),
                              ("heldout_pitch_width",{"held":True,"extrapolate":True})):
            target,pitch=draw(rng,80,**options)
            bias=rng.uniform(-.24,.24,size=target.shape)
            traces={}
            for name in ("dsp","learned"):
                cmd=target.copy()
                hist=[]
                for _ in range(5):
                    state=plant(cmd,bias)
                    y=render.audio(state,pitch,breath=0)
                    obs,data=from_harmonics(y)
                    estimate=sparse_fit(data) if name=="dsp" else denormalize(infer(net,compressed(obs)))
                    error=np.abs(normalize(state)-target)
                    f_error=np.abs(estimate-state)/state
                    hist.append(dict(mae=float(error.mean()),recovered=float(np.mean(
                        np.all(error[:,:3]<=.05,axis=1)&np.all(error[:,3:]<=.10,axis=1))),
                        observer_center_mape=float(f_error[:,:3].mean()),
                        observer_width_mape=float(f_error[:,3:].mean())))
                    cmd=np.clip(cmd+.82*np.clip(target-normalize(estimate),-.28,.28),-.33,1.33)
                traces[name]=hist
            results[group]=traces
        outcome.append(dict(seed=seed,results=results))
        print(seed,{g:{k: (v[-1]["recovered"],round(v[-1]["mae"],4)) for k,v in t.items()}
                    for g,t in results.items()},flush=True)
    save(root/"harmonic-feedback.json",outcome)


if __name__=="__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("root",type=Path)
    run(args.parse_args().root)
