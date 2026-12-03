"""Learn the timing and spectrum of generated stop-release gestures."""
import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfiltfilt

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import audio, load, save

from .phoneme_production import LEXICON
from .teacher_boundaries import prior_edges, teacher_donors, transferred_edges
from .word_production import BANK, FRAMES, frame_features

ROOT=Path("artifacts/resonance")
PHONES=("p","t","k","b","d","g")
BANDS=((850,1600),(1600,2700),(2700,4000),(4000,5200))
RATE=repair.RATE
FILTERS=[butter(4, band, btype="bandpass", fs=RATE, output="sos") for band in BANDS]
SEED=40682


def rms(signal):
    return float(np.sqrt(np.mean(signal**2)))


def design(phone,voice,voices,seconds,final):
    return np.r_[1.,np.eye(len(PHONES))[PHONES.index(phone)],np.eye(len(voices))[voices.index(voice)],
                 np.log(max(.02,seconds)),float(final)]


def measurements(lanes,start,stop,relative_to,clip):
    if stop-start<12 or relative_to<1e-5:
        raise ValueError("Invalid calibrated release interval")
    power=np.stack([uniform_filter1d(x*x,size=round(.002*RATE),mode="nearest") for x in lanes])
    power=np.maximum(power,0)
    total=power[1:].sum(axis=0)
    low=start+(stop-start)//4
    high=min(len(total),stop+round(.008*RATE))
    choices=np.arange(low,max(low+1,high))
    step=max(1,round(.003*RATE))
    rise=np.maximum(total[choices]-total[np.maximum(choices-step,0)],0)
    peak=int(choices[np.argmax(rise)])
    center=(peak-start)/max(stop-start,1)
    energy=power[:,max(0,peak-step):peak+step+1].mean(axis=1)
    amplitude=np.sqrt(energy)/relative_to
    first=max(start,peak-round(.014*RATE))
    last=max(first+1,peak-round(.004*RATE))
    closure=rms(clip[first:last])/relative_to
    return np.r_[np.clip(center,.18,1.),np.log(np.clip(amplitude,1e-4,1.5)),
                 np.log(np.clip(closure,1e-4,1.5))]


def fit(plan,library,out):
    lexicon=load(LEXICON)
    excluded={r[key] for r in load(plan/"prompts.json") for key in ("word","alternate")}
    held=set(load(ROOT/"teacher-boundaries-1/donor-audit.json")["held"])
    donors,_=teacher_donors(library,lexicon,held|excluded)
    voices=sorted(load(BANK/"voices.json"))
    x,y,rows=[],[],[]
    for (voice,word),pcm in sorted(connected.samples(BANK/"connected-word-bank").items()):
        if word not in donors or not set(lexicon[word]).intersection(PHONES):
            continue
        clip=timing.trim_unit(pcm)
        tracks=frame_features(clip)
        boundaries=transferred_edges(donors[word],tracks)
        lanes=[sosfiltfilt(f,clip) for f in FILTERS]
        cuts=np.rint(boundaries*len(clip)/FRAMES).astype(int)
        for index,(phone,a,b) in enumerate(zip(lexicon[word],cuts[:-1],cuts[1:],strict=True)):
            if phone not in PHONES or b-a<round(.018*RATE):
                continue
            final=index==len(cuts)-2
            x.append(design(phone,voice,voices,(b-a)/RATE,final))
            y.append(measurements(lanes,int(a),int(b),rms(clip),clip))
            rows.append(dict(voice=voice,word=word,phone=phone,final=final,seconds=(b-a)/RATE))
    x,y=np.asarray(x),np.asarray(y)
    if set(PHONES)-{r["phone"] for r in rows}:
        raise ValueError("An intended stop has no donor observations")
    regularization=np.eye(x.shape[1])*2
    regularization[0,0]=0
    weights=np.linalg.solve(x.T@x+regularization,x.T@y)
    np.savez(out/"release-fit.npz",voices=voices,weights=weights)
    save(out/"training.json",dict(training_segments=rows,excluded_words=sorted(held|excluded),
         release_position_mae=float(np.mean(abs((x@weights)[:,0]-y[:,0]))),
         detector="Fastest rise in smoothed upper-band energy in the second part of the phoneme interval. "
                  "Transferred native phone timing is approximate." ))
    return voices,weights


def sources(span,params,seed,word_level):
    start,stop=span
    length=stop-start
    clock=np.arange(length)
    center=np.clip(params[0],.2,.96)*(length-1)
    burst=np.exp(-.5*((clock-center)/(RATE*.0045))**2)
    spread=np.ones(length)
    ramp=min(length//3,round(.003*RATE))
    edge=.5-.5*np.cos(np.linspace(0,np.pi,ramp))
    for envelope in (burst,spread):
        envelope[:ramp]*=edge
        envelope[-ramp:]*=edge[::-1]
    generator=np.random.default_rng(seed)
    waves=[np.zeros(length),np.zeros(length)]
    energies=[[],[]]
    for band,parameter in zip(FILTERS,params[1:1+len(FILTERS)],strict=True):
        level=np.exp(np.clip(parameter,-9,np.log(1.5)))
        noise=sosfiltfilt(band,generator.standard_normal(length+256))[128:-128]
        pulse=noise*burst
        pulse*=word_level*level/max(rms(noise),1e-9)
        diffuse=noise*spread
        diffuse*=rms(pulse)/max(rms(diffuse),1e-9)
        for i,source in enumerate((pulse,diffuse)):
            waves[i]+=source
            energies[i].append(float(np.dot(source,source)))
    return waves,energies,float(center/RATE)


def emit_pair(base,span,params,seed,level):
    bands,energies,center=sources(span,params,seed,level)
    a,b=span
    outputs=[]
    maximum=max(float(np.max(abs(base[a:b]+signal))) for signal in bands)
    gain=min(1.,max(0.,(.98-float(np.max(abs(base[a:b]))))/max(1e-6,maximum-float(np.max(abs(base[a:b]))))))
    for signal in bands:
        wave=base.copy()
        wave[a:b]+=signal*gain
        outputs.append(wave)
    return outputs,dict(energies=energies,burst_center_seconds=center,common_headroom_scale=gain)


def close(base,span,center,level,expected_ratio):
    a,b=span
    release=min(b-1,a+round(center*RATE))
    first=max(a,release-round(.014*RATE))
    last=max(first+1,release-round(.004*RATE))
    old=rms(base[first:last])
    scale=min(1.,expected_ratio*level/max(1e-6,old))
    wave=base.copy()
    envelope=np.ones(last-first)
    width=min(round(.003*RATE),(last-first)//2)
    if width:
        ramp=.5-.5*np.cos(np.linspace(0,np.pi,width))
        envelope[:width],envelope[-width:]=ramp,ramp[::-1]
    wave[first:last]*=1-(1-scale)*envelope
    return wave,dict(interval=[first,last],gain=scale)


def run(plan,out,library,reuse=None):
    out.mkdir(parents=True,exist_ok=False)
    voices,weights=fit(plan,library,out)
    baseline={r["uid"]:r for r in load(ROOT/"phone-contrast-1/audio.json")}
    lexicon=load(LEXICON)|load(plan/"extra-pronunciations.json")
    prior=load(ROOT/"teacher-boundaries-1/duration-prior.json")
    rows=[]
    controls={r["uid"]:r["files"] for r in load(reuse/"audio.json")} if reuse is not None else {}
    for ordinal,row in enumerate(load(plan/"prompts.json")):
        uid=row["uid"]
        state=baseline[uid]
        paths={k:state["files"][k] for k in ("intended","planted")}
        phones=lexicon[row["word"]]
        phone=phones[row["changed_phone"]]
        receipts={}
        if phone in PHONES:
            start,stop=state["intervals"][-1]
            for arm,word in (("intended",row["word"]),("planted",row["alternate"])):
                a,b=prior_edges(lexicon[word],prior)[row["changed_phone"]:row["changed_phone"]+2]
                span=start+round(a*(stop-start)/FRAMES),start+round(b*(stop-start)/FRAMES)
                duration=(span[1]-span[0])/RATE
                params=design(phone,row["voice_index"],voices,duration,row["changed_phone"]==len(phones)-1)@weights
                base=audio(paths[arm])
                level=rms(base[start:stop])
                sounds,receipt=emit_pair(base,span,params,SEED+ordinal,level)
                closure,closure_receipt=close(base,span,receipt["burst_center_seconds"],level,np.exp(np.clip(params[-1],-9,1)))
                with_release=closure+(sounds[0]-base)
                sounds.extend([closure,with_release])
                receipt["closure"]=closure_receipt
                receipts[arm]=dict(receipt,sample_span=span)
                for variant,signal in zip(("timed","spread","closure","closure-release"),sounds,strict=True):
                    name=f"{arm}-{variant}"
                    if name in controls.get(uid,{}) and Path(controls[uid][name]).is_file():
                        paths[name]=controls[uid][name]
                        continue
                    path=out/f"{uid}-{name}.wav"
                    repair.emit(path,signal)
                    paths[name]=str(path)
        rows.append(dict(row,files=paths,release_receipts=receipts))
    save(out/"audio.json",rows)
    save(out/"protocol.json",dict(cases=len(rows),release_cases=sum(bool(row["release_receipts"]) for row in rows),
         phones=PHONES,bands_hz=BANDS,trial="Target-conditioned four-band generated burst, compared with equal energy "
                "per source band spread across the same span. Same timing, phase seeds and frozen waveform underneath.",
         training="Ridge regression on normalized release timing and four log band energies from carrier segments.",
         closure="Additional arms learn native pre-release attenuation, with or without the same timed burst.",
         explicit="Burst width, filter operations and additive mixing are fixed. No recorded waveform is used as a release.",
         inference_reference_recording=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--library",type=Path,required=True)
    parser.add_argument("--reuse-releases",type=Path)
    args=parser.parse_args()
    run(args.plan,args.out,args.library,args.reuse_releases)
