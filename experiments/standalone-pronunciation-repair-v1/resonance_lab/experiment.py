"""Matched acoustic-feedback experiment with hidden plant perturbations."""
import argparse
from pathlib import Path
from time import perf_counter
import json

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from scipy.ndimage import median_filter
from scipy.optimize import least_squares

from primitives import write_audio
from .operator import (FREQ,PLANT_HIGH,PLANT_LOW,RATE,STEP,Renderer,denormalize,normalize,
                       teacher_kernel,teacher_shape)

HARMS = np.arange(1,11)
PITCH_GRID = np.arange(64,253,STEP)
PITCH_INDEX = PITCH_GRID[:,None]*HARMS//STEP-1
OBS = (slice(60,210),slice(230,490),slice(525,860))
VOWELS = {
    "ee": [305,1830,3160], "eh": [510,1750,2690], "ah": [744,1420,2730],
    "aw": [610,1190,2900], "uh": [390,1130,2370],
}


def save(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")


def train(net,x,y,steps,transform=lambda z:z,lr=.002,*,sample_weights=None):
    x,y=mx.array(x,dtype=mx.float32),mx.array(y,dtype=mx.float32)

    def loss(model,batch,truth):
        return mx.mean((transform(model(batch))-truth)**2)
    grad=nn.value_and_grad(net,loss)
    opt=optim.Adam(lr)
    rng=np.random.default_rng(4009)
    for step in range(steps):
        if sample_weights is None:
            indices = rng.integers(len(x), size=128, dtype=np.int32)
        else:
            indices = rng.choice(len(x), size=128, p=sample_weights).astype(np.int32)
        batch = mx.array(indices)
        value,g=grad(net,x[batch],y[batch])
        opt.update(net,g)
        mx.eval(net.parameters(),opt.state,value)
        if step==steps*3//4:
            opt.learning_rate=lr*.25
    return float(value.item())


def spectrum(wave):
    magnitude=np.abs(np.fft.rfft(np.atleast_2d(wave),axis=-1)[:,1:-1])
    median=median_filter(magnitude,size=(1,9),mode="nearest")
    ratios=np.log(np.maximum(magnitude,1e-7)/np.maximum(median,1e-7))
    value=np.mean(ratios[:,PITCH_INDEX],axis=-1)
    f0=PITCH_GRID[value.argmax(axis=1)]
    harmonic=FREQ[None,:]%f0[:,None]==0
    # Interpolate missing bins across the voiced comb. The supplied command does not
    # identify the pitch or spectral mask for the observer.
    envelopes=[]
    for amp,mask in zip(magnitude,harmonic):
        clean=np.interp(FREQ,FREQ[~mask],amp[~mask])
        envelopes.append(clean/np.maximum(np.mean(clean),1e-8))
    return f0,np.asarray(envelopes)


def measurements(envelopes):
    f=FREQ[::3]
    measurements=[]
    for y in envelopes:
        centers=[FREQ[s][np.argmax(y[s])] for s in OBS]
        start=np.r_[centers,[170.,170.,170.]]
        start=np.clip(start,PLANT_LOW+1,PLANT_HIGH-1)
        observed=np.log(np.maximum(y[::3],1e-8))
        observed-=observed.mean()

        def residual(p):
            curve=np.log(teacher_shape(p,f))
            return curve-curve.mean()-observed
        fit=least_squares(residual,start,bounds=(PLANT_LOW,PLANT_HIGH),
                          max_nfev=24,ftol=8e-5,xtol=8e-5)
        measurements.append(fit.x)
    return np.asarray(measurements)


def analyzer():
    return nn.Sequential(nn.Linear(126,96),nn.GELU(),nn.Linear(96,64),nn.GELU(),nn.Linear(64,6))


def compressed(envelopes):
    cuts=np.linspace(0,len(FREQ),127,dtype=int)
    return np.stack([np.mean(np.log(np.maximum(envelopes[:,a:b],1e-5)),axis=1)
                     for a,b in zip(cuts[:-1],cuts[1:])],axis=1).astype(np.float32)


def infer(net,x):
    return np.asarray(net(mx.array(x,dtype=mx.float32)))


def controller():
    return nn.Sequential(nn.Linear(18,72),nn.GELU(),nn.Linear(72,48),nn.GELU(),nn.Linear(48,6))


def inputs(command,target,observation):
    return np.concatenate((command,target,observation),axis=-1)


def draw(rng,n,held=False,extrapolate=False):
    states=rng.uniform(.10,.90,size=(n,6))
    # The held-out pair moves entirely onto opposite sides from the training pair.
    order=rng.choice([-1,1],n)
    states[:,0]=.50+order*rng.uniform(.08,.34,n)
    states[:,1]=.50+order*rng.uniform(.08,.34,n)*(-1 if held else 1)
    if extrapolate:
        states[:,3:] = rng.uniform(.94,1.12,(n,3))
    pitch_choices=PITCH_GRID[(PITCH_GRID>=80)&(PITCH_GRID<=172)]
    if extrapolate:
        pitch_choices=PITCH_GRID[(PITCH_GRID>=192)&(PITCH_GRID<=228)]
    pitches=rng.choice(pitch_choices,n)
    return states,pitches


def plant(command,bias):
    return np.clip(denormalize(command+bias),PLANT_LOW,PLANT_HIGH)


def outcomes(renderer,target,bias,pitch,learner,measure,mode):
    command=target.copy()
    history=[]
    reference=renderer.gains(denormalize(target))
    for i in range(5):
        states=plant(command,bias)
        wave=renderer.audio(states,pitch)
        f0,env=spectrum(wave)
        err=np.abs(normalize(states)-target)
        exact=np.abs(states-denormalize(target))
        history.append(dict(normalized_mae=float(err.mean()),pitch_accuracy=float(np.mean(f0==pitch)),
            formant_mae_hz=float(exact[:,:3].mean()),width_mae_hz=float(exact[:,3:].mean()),
            waveform_envelope_rmse=float(np.sqrt(np.mean((env-reference/reference.mean(axis=1,keepdims=True))**2))),
            recovery=float(np.mean(np.all(err[:,:3]<=.05,axis=1)&np.all(err[:,3:]<=.10,axis=1)))))
        if i==4 or mode=="open":
            continue
        observation=measure(env)
        delta= .85*(target-observation) if mode=="proportional" else infer(learner,inputs(command,target,observation))
        command=np.clip(command+np.clip(delta,-.26,.26),-.33,1.33)
    return history


def vowels(renderer,rng):
    prototypes=np.array(list(VOWELS.values()))
    labels=np.repeat(np.arange(len(prototypes)),24)
    centers=prototypes[labels]+rng.normal(0,[23,42,53],(len(labels),3))
    states=np.c_[centers,rng.uniform(105,280,(len(labels),3))]
    pitches=rng.choice(np.arange(76,221,STEP),len(labels))
    f0,env=spectrum(renderer.audio(states,pitches))
    f=measurements(env)[:,:3]
    guessed=np.argmin(np.sum(((f[:,None,:]-prototypes[None,:,:])/[130,280,280])**2,axis=2),axis=1)
    return dict(accuracy=float(np.mean(guessed==labels)),items=len(labels),pitch_accuracy=float(np.mean(f0==pitches)),
                label_definition="Five synthetic prototype regions. No human speech recognition claimed.")


def transfer(renderer):
    probes=np.arange(20,20000,13)
    cases=[("musical",np.array([145.,620.,1490.,42.,110.,210.])),
           ("radio-frequency-scaled",np.array([7800.,11200.,16850.,520.,740.,410.]))]
    result={}
    for name,params in cases:
        learned=renderer.gains(params,probes)
        expected=teacher_shape(params,probes)
        result[name]=dict(nrmse=float(np.sqrt(np.mean((learned-expected)**2))/np.sqrt(np.mean(expected**2))),
                          independent_training_updates=0, frequencies_hz=params[:3].tolist(),
                          bandwidths_hz=params[3:].tolist())
    return result


def main(out,seed,items):
    out.mkdir(parents=True,exist_ok=False)
    begin=perf_counter()
    rng=np.random.default_rng(seed)
    mx.random.seed(seed)
    renderer=Renderer(phase_seed=seed)
    # Use a dense deterministic teacher grid plus equally sampled near-center points.
    z=np.r_[np.linspace(0,1,4600),rng.uniform(0,.7,1800)].astype(np.float32)
    loss=train(renderer.kernel,z[:,None],teacher_kernel(z)[:,None],1500)
    renderer.kernel.save_weights(str(out/"resonance.safetensors"))
    renderer.refresh()

    state,pitches=draw(rng,items)
    commands=state+rng.normal(0,.09,state.shape)
    bias=rng.uniform(-.28,.28,commands.shape)
    physically=plant(commands,bias)
    f0,waves=spectrum(renderer.audio(physically,pitches))
    actual=normalize(physically)
    learned_analyzer=analyzer()
    analyzer_loss=train(learned_analyzer,compressed(waves),actual,1450)
    learned_analyzer.save_weights(str(out/"analyzer.safetensors"))
    dsp=measurements(waves)
    dsp_observation=normalize(dsp)
    neural_observation=infer(learned_analyzer,compressed(waves))
    learned=controller()
    # Same controller trains with observations from either observer, not latent plant values.
    patterns=np.concatenate((inputs(commands,state,dsp_observation),
                             inputs(commands,state,neural_observation)),axis=0)
    desired=np.clip(state-(commands+bias),-.31,.31)
    controller_loss=train(learned,patterns,np.concatenate([desired,desired]),1100)
    learned.save_weights(str(out/"controller.safetensors"))

    result={}
    for arm,kwargs in (("in_distribution",{}),("heldout_combinations",{"held":True}),
                       ("heldout_pitch_width",{"held":True,"extrapolate":True})):
        goal,pitch=draw(rng,80,**kwargs)
        perturb=rng.uniform(-.27,.27,goal.shape)
        perturbed=plant(goal,perturb)
        f0,env=spectrum(renderer.audio(perturbed,pitch))
        neural=lambda envelope:infer(learned_analyzer,compressed(envelope))
        classical=lambda envelope:normalize(measurements(envelope))
        estimates={"dsp":measurements(env),"learned":denormalize(neural(env))}
        diagnostics={key:dict(center_relative_mae=float(np.mean(np.abs(value[:,:3]-perturbed[:,:3])/perturbed[:,:3])),
                              bandwidth_relative_mae=float(np.mean(np.abs(value[:,3:]-perturbed[:,3:])/perturbed[:,3:])))
                     for key,value in estimates.items()}
        result[arm] = dict(pitch_accuracy=float(np.mean(f0==pitch)),observer=diagnostics,
            arms={key:outcomes(renderer,goal,perturb,pitch,learned,observer,mode) for key,observer,mode in (
             ("open",classical,"open"),("proportional_dsp",classical,"proportional"),
             ("learned_dsp",classical,"learned"),("learned_analyzer",neural,"learned"))})
        print(arm,{k:(round(v[-1]["normalized_mae"],4),v[-1]["recovery"]) for k,v in result[arm]["arms"].items()},flush=True)
    for name, formants in VOWELS.items():
        state=np.array([formants+[145,155,180]])
        wave=renderer.audio(state,[128])[0]
        write_audio(out/(name+".wav"),wave,RATE)
    save(out/"results.json",dict(seed=seed,training_cases=items,
        loss=dict(kernel=loss,analyzer=analyzer_loss,controller=controller_loss),
        conditions=result,synthetic_vowels=vowels(renderer,rng),transfer=transfer(renderer),
        elapsed_seconds=perf_counter()-begin,external_tts_calls=0,
        audit=dict(learned=["existing sine oscillator","one resonance kernel","audio analyzer","correction controller"],
                   explicit=["phase addresses and lookup","seeded dense excitation phases","harmonic selection",
                             "numerical scaling and additive sum","FFT analyzer frontend","optional analytic DSP verifier",
                             "command state and projection onto safe bounds"])))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--seed",default=40101,type=int)
    parser.add_argument("--items",default=960,type=int)
    args=parser.parse_args()
    main(args.out,args.seed,args.items)
