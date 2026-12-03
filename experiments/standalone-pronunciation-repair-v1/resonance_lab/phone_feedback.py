"""Train an auditory phone observer and a controller for planted substitutions."""
import argparse
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from scipy.signal import resample_poly

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import load, save

from .experiment import infer, train
from .phoneme_production import LEXICON
from .teacher_boundaries import teacher_donors, transferred_edges
from .word_production import AcousticProduction, BANK, FRAMES, RATE, WIDTH, frame_features

PHONES = ("p", "t", "k", "s", "S", "f", "m", "n")
TEST_VOICES = (12, 48)
POINTS = 12
SEED = 39149
AMP = .6
COUNT = round(.18 * RATE)
ROOT = Path("artifacts/resonance")


def resize(frames):
    source = np.linspace(0, 1, len(frames))
    target = np.linspace(0, 1, POINTS)
    return np.column_stack([np.interp(target, source, track) for track in frames.T]).astype(np.float32)


def corpus(lib, recording_bank):
    lexicon = load(LEXICON)
    held = set(load(ROOT/"teacher-boundaries-1/donor-audit.json")["held"])
    donors, _ = teacher_donors(lib,lexicon,set())
    result = []
    for (voice,word),pcm in sorted(recording_bank.items()):
        if word not in donors:
            continue
        clip = timing.trim_unit(pcm)
        controls = frame_features(clip)
        edges = transferred_edges(donors[word],controls)
        for phone,a,b in zip(lexicon[word],edges[:-1],edges[1:],strict=True):
            if phone not in PHONES:
                continue
            begin,end = np.rint(np.array([a,b])*len(clip)/FRAMES).astype(int)
            segment = clip[begin:end]
            if len(segment) < round(.028*repair.RATE):
                continue
            result.append(dict(voice=voice,word=word,phone=phone,held=word in held,
                               segment=segment,controls=resize(controls[a:b])))
    return result


def features(wave):
    # Independent waveform measures include spectral shape, level and voicing.
    profile = frame_features(wave,np.linspace(.10,.90,POINTS))
    bands = profile[:,:WIDTH]
    color = np.stack([bands[:,slice(0,6)].mean(axis=1),bands[:,slice(6,16)].mean(axis=1),
                      bands[:,slice(16,26)].mean(axis=1),bands[:,slice(26,32)].mean(axis=1)],axis=1)
    change = np.diff(color,axis=0,prepend=color[:1])
    return np.column_stack([color,change,profile[:,-3:]]).astype(np.float32).ravel()


def render(engine, state, seed):
    wide = resample_poly(engine.render(state,COUNT,seed),repair.RATE,RATE)
    return np.clip(wide,-.99,.99)


def fit_observer(rows):
    raw = np.stack([features(r["segment"]) for r in rows])
    labels = np.eye(len(PHONES),dtype=np.float32)[[PHONES.index(r["phone"]) for r in rows]]
    mean,scale = raw.mean(axis=0),raw.std(axis=0).clip(min=.1)
    model = nn.Sequential(nn.Linear(raw.shape[1],72),nn.GELU(),nn.Linear(72,48),
                          nn.GELU(),nn.Linear(48,len(PHONES)))
    loss = train(model,(raw-mean)/scale,labels,1300,transform=lambda logits:mx.softmax(logits,axis=-1))
    def probabilities(raw_features):
        logits = infer(model,((raw_features-mean)/scale)[None,:])[0]
        values = np.exp(logits-logits.max())
        return values/values.sum()
    return model,probabilities,mean,scale,loss


def tables(rows):
    states = np.stack([r["controls"] for r in rows])
    mean = states.mean(axis=0)
    scale = states.reshape(-1,states.shape[-1]).std(axis=0).clip(min=.12)
    prototypes = {phone:np.mean([r["controls"] for r in rows if r["phone"]==phone],axis=0)
                  for phone in PHONES}
    return mean,scale,prototypes


def gate_state(state):
    result=state.copy()
    result[:,:WIDTH]=np.clip(result[:,:WIDTH],-4,4)
    result[:,-3]=np.clip(result[:,-3],-9,-1)
    result[:,-2]=np.clip(result[:,-2],np.log(80),np.log(340))
    result[:,-1]=np.clip(result[:,-1],0,1)
    return result


def inspection(raw, probabilities):
    structured=raw.reshape(POINTS,-1)
    ranked=np.argsort(probabilities)[::-1][:3]
    return dict(competing_phones=[(PHONES[i],float(probabilities[i])) for i in ranked],
                spectral_group_trace=structured[:,:4].tolist(),spectral_change_trace=structured[:,4:8].tolist(),
                log_level_trace=structured[:,8].tolist(),pitch_estimate_hz=np.exp(structured[:,9]).tolist(),
                voicing_trace=structured[:,10].tolist())


def run(out,lib):
    out.mkdir(parents=True,exist_ok=False)
    mx.random.seed(SEED)
    rng=np.random.default_rng(SEED)
    # Acquire two independent native capture protocols. Neither fit sees held words or voices.
    all_rows=corpus(lib,connected.samples(BANK/"connected-word-bank"))
    isolated=corpus(lib,repair.units(BANK))
    observed=[r for r in isolated if not r["held"] and r["voice"] not in TEST_VOICES]
    training=[r for r in all_rows if not r["held"] and r["voice"] not in TEST_VOICES]
    test=[r for r in all_rows if r["held"] and r["voice"] in TEST_VOICES]
    examiner=[r for r in isolated if r["held"] and r["voice"] in TEST_VOICES]
    if not all((observed,training,test,examiner)):
        raise ValueError("A required audio split is empty")
    model,judge,obs_mean,obs_scale,observer_loss=fit_observer(observed)
    model.save_weights(str(out/"observer.safetensors"))
    mean,scale,prototypes=tables(training)
    engine=AcousticProduction()
    encodings={p:np.eye(len(PHONES),dtype=np.float32)[i] for i,p in enumerate(PHONES)}

    def encode(target,state,raw):
        return np.r_[encodings[target],((state-mean)/scale).ravel(),(raw-obs_mean)/obs_scale]

    x,y=[],[]
    for index,target in enumerate(training):
        for repetition in range(3):
            pool=[r for r in training if r["phone"]!=target["phone"] and r["voice"]==target["voice"]]
            source=pool[int(rng.integers(len(pool)))]
            amount=rng.uniform(.65,1)
            current=gate_state(target["controls"]*(1-amount)+source["controls"]*amount)
            raw=features(render(engine,current,SEED+3*index+repetition))
            x.append(encode(target["phone"],current,raw))
            y.append(((target["controls"]-current)/scale).ravel())
    x,y=np.asarray(x),np.asarray(y)
    def fit_controller(inputs,name):
        mx.random.seed(SEED+9)
        network=nn.Sequential(nn.Linear(x.shape[-1],112),nn.GELU(),nn.Linear(112,80),
                              nn.GELU(),nn.Linear(80,y.shape[-1]))
        value=train(network,inputs,y,1700)
        network.save_weights(str(out/f"{name}.safetensors"))
        return network,value

    no_feedback=x.copy()
    no_feedback[:,-len(obs_mean):]=0
    controller,loss=fit_controller(x,"correction")
    state_only,state_only_loss=fit_controller(no_feedback,"state-only")
    np.savez(out/"normalization.npz",controls_mean=mean,controls_scale=scale,
             observation_mean=obs_mean,observation_scale=obs_scale,
             prototypes=np.stack([prototypes[p] for p in PHONES]))
    files=[]
    traces=[]
    for index,target in enumerate(test):
        pool=[r for r in test if r["phone"]!=target["phone"] and r["voice"]==target["voice"]]
        source=pool[int(rng.integers(len(pool)))]
        expected=target["phone"]
        seed=89300+index
        initial=gate_state(source["controls"])
        state=initial.copy()
        raw=features(render(engine,state,seed))
        start=judge(raw)
        steps=[inspection(raw,start)]
        for _ in range(3):
            delta=infer(controller,encode(expected,state,raw)[None,:])[0].reshape(state.shape)*scale
            proposal=gate_state(state+AMP*delta)
            candidate=features(render(engine,proposal,seed))
            prob=judge(candidate)
            if prob[PHONES.index(expected)] > judge(raw)[PHONES.index(expected)]:
                state,raw=proposal,candidate
            steps.append(inspection(raw,judge(raw)))
        open_state=initial.copy()
        for _ in range(3):
            inputs=encode(expected,open_state,obs_mean)
            delta=infer(state_only,inputs[None,:])[0].reshape(state.shape)*scale
            open_state=gate_state(open_state+AMP*delta)
        variants={"wrong":initial,"prototype":gate_state(prototypes[expected]),
                  "state-only":open_state,"closed-loop":state}
        paths={}
        for arm,controls in variants.items():
            path=out/f"{index:03d}-{arm}.wav"
            repair.emit(path,render(engine,controls,seed))
            paths[arm]=str(path)
        files.append(dict(uid=f"phone-{index:03d}",expected=expected,wrong=source["phone"],
                          word=target["word"],voice=target["voice"],files=paths))
        traces.append(dict(uid=f"phone-{index:03d}",expected=expected,wrong=source["phone"],
                           steps=steps,prototype=inspection(features(render(engine,variants["prototype"],seed)),
                           judge(features(render(engine,variants["prototype"],seed))))))
    truth=np.array([PHONES.index(r["phone"]) for r in examiner])
    guessed=np.array([judge(features(r["segment"])).argmax() for r in examiner])
    save(out/"audio.json",files)
    save(out/"traces.json",traces)
    save(out/"protocol.json",dict(phones=PHONES,test_voices=TEST_VOICES,observer_fit_clips=len(observed),
         correction_training_examples=len(x),test_cases=len(test),native_observer_test_cases=len(examiner),
         native_observer_correct=int(np.sum(truth==guessed)),observer_fit_loss=observer_loss,controller_fit_loss=loss,
         state_only_fit_loss=state_only_loss,state_only_control="Same network, training cases and three iterations. "
         "Waveform features are masked during training and inference, and it takes each proposed update.",
         corruption="A full planted substitution of another consonant's generated control trajectory.",
         inference="Correction consumes expected phone ID, current controls and waveform features. Held target waveforms and "
                   "their control tracks are excluded from the repair and prototype arms.",
         limitation="Phone slices, fixed duration and planted starting errors. Spectral group and change traces are cues, "
                    "not measured physical formants or calibrated estimates of nasality."))
    print("Native observer correct",int(np.sum(truth==guessed)),"/",len(examiner),"repair cases",len(test),flush=True)


def calibrate(out,lib):
    isolated=corpus(lib,repair.units(BANK))
    source={(row["voice"],row["word"],row["phone"]):row["segment"] for row in isolated}
    rows=[]
    length=round(.18*repair.RATE)
    for index,row in enumerate(load(out/"audio.json")):
        key=(row["voice"],row["word"],row["expected"])
        if key not in source:
            continue
        word=source[key]
        first=max(0,(len(word)-length)//2)
        word=word[first:first+length]
        before=(length-len(word))//2
        word=np.pad(word,(before,length-len(word)-before))
        path=out/f"{index:03d}-native-calibration.wav"
        repair.emit(path,word)
        rows.append(dict(row,files={"native-calibration":str(path)}))
    save(out/"native-calibration.json",rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--library",type=Path,required=True)
    parser.add_argument("--calibration-only",action="store_true")
    args=parser.parse_args()
    (calibrate if args.calibration_only else run)(args.out,args.library)
