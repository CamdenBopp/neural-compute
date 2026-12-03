"""Use the learned resonance operator for waveform analysis as well as generation."""
import argparse
from pathlib import Path
from time import perf_counter

import mlx.core as mx
import mlx.optimizers as optim
import numpy as np

from .experiment import analyzer, compressed, draw, infer, normalize, plant, save
from .harmonic_feedback import from_harmonics, sparse_fit
from .operator import FLOOR, LOW, PLANT_HIGH, PLANT_LOW, SPAN, WEIGHTS, Renderer


def invert(kernel,data,initial,iterations=90):
    count=max(len(r[0]) for r in data)
    freq=np.zeros((len(data),count),dtype=np.float32)
    target=np.zeros_like(freq)
    mask=np.zeros_like(freq)
    for i,(probe,amps) in enumerate(data):
        end=len(probe)
        freq[i,:end]=probe
        target[i,:end]=np.log(np.maximum(amps,1e-7))
        mask[i,:end]=(probe>=200)&(probe<=3650)
    freq,target,mask=(mx.array(x) for x in (freq,target,mask))
    low,span,weights=map(mx.array,(LOW,SPAN,WEIGHTS))
    lower,upper=(mx.array(np.asarray(normalize(x),dtype=np.float32)) for x in (PLANT_LOW,PLANT_HIGH))
    valid=mx.maximum(mx.sum(mask,axis=1,keepdims=True),1)

    def centered(y):
        return y-mx.sum(y*mask,axis=1,keepdims=True)/valid

    truth=centered(target)

    def objective(state):
        actual=low+span*state
        distance=mx.abs(freq[:,:,None]-actual[:,None,:3])
        points=distance/(distance+.5*actual[:,None,3:])
        resonance=mx.maximum(kernel(points.reshape(-1,1)).reshape(*points.shape),0)
        model=centered(mx.log(FLOOR+resonance@weights))
        return mx.sum(((model-truth)**2)*mask)/mx.sum(valid)

    value_and_grad=mx.value_and_grad(objective)
    p=mx.clip(mx.array(initial,dtype=mx.float32),lower,upper)
    first=mx.zeros_like(p)
    second=mx.zeros_like(p)
    for step in range(1,iterations+1):
        value,grad=value_and_grad(p)
        first=.9*first+.1*grad
        second=.999*second+.001*grad**2
        update=(first/(1-.9**step))/(mx.sqrt(second/(1-.999**step))+1e-7)
        rate=.025 if step<iterations*.62 else .006
        p=mx.clip(p-rate*update,lower,upper)
        mx.eval(p,first,second,value)
    return np.asarray(p)


def run(root):
    reports=[]
    for directory in sorted(root.glob("feedback-seed-*")):
        if not (directory/"sparse-analyzer.safetensors").is_file():
            continue
        seed=int(directory.name.rsplit("-",1)[1])
        rng=np.random.default_rng(seed+705)
        renderer=Renderer(directory/"resonance.safetensors",phase_seed=seed)
        neural=analyzer()
        neural.load_weights(str(directory/"sparse-analyzer.safetensors"))
        profiles={}
        for scope,args in (("new_combinations",dict(held=True)),("pitch_width_extrapolation",dict(held=True,extrapolate=True))):
            goal,pitch=draw(rng,64,**args)
            bias=rng.uniform(-.25,.25,size=goal.shape)
            test={}
            for method in ("direct","learned_inverse","dsp_fit"):
                t=perf_counter()
                cmd=goal.copy()
                steps=[]
                for k in range(5):
                    state=plant(cmd,bias)
                    measurements=renderer.audio(state,pitch,breath=0.)
                    coarse,data=from_harmonics(measurements)
                    nn_observation=infer(neural,compressed(coarse))
                    if method=="learned_inverse":
                        observed=invert(renderer.kernel,data,nn_observation)
                    elif method=="dsp_fit":
                        observed=normalize(sparse_fit(data))
                    else:
                        observed=nn_observation
                    e=abs(normalize(state)-goal)
                    o=abs(observed-normalize(state))
                    steps.append(dict(normalized_error=float(e.mean()),observer_mae=float(o.mean()),
                      recovered=float(np.mean(np.all(e[:,:3]<=.05,axis=1)&np.all(e[:,3:]<=.10,axis=1)))))
                    cmd=np.clip(cmd+.83*np.clip(goal-observed,-.28,.28),-.33,1.33)
                test[method]=dict(seconds=perf_counter()-t,steps=steps)
            profiles[scope]=test
        reports.append(dict(seed=seed,profiles=profiles))
        print(seed,{g:{name:(t["steps"][-1]["recovered"],round(t["seconds"],2)) for name,t in v.items()}
                    for g,v in profiles.items()},flush=True)
    assert len(reports)==3
    save(root/"learned-inverse.json",reports)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    run(p.parse_args().directory)
