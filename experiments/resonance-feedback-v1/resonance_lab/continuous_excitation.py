"""Ablate persistent excitation state without retraining the speech planner."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import audio,load,save

from .phone_text import PhoneText
from .word_production import NOISE_HZ,RATE,SEED,sentence,word_windows

ROOT=Path("artifacts/resonance")
ARMS=("carried-phase","carried-phase-and-noise","carried-phase-and-jittered-noise","continuous-controls")


def trajectory(tracks,windows,count):
    numerator=np.zeros(count)
    denominator=np.zeros(count)
    for control,(first,last,left,right) in zip(tracks,windows,strict=True):
        sample=np.arange(last-first)
        weights=np.ones(len(sample))
        if left:
            weights[:2*left]*=.5-.5*np.cos(np.linspace(0,np.pi,2*left))
        if right:
            weights[-2*right:]*=.5-.5*np.cos(np.linspace(np.pi,0,2*right))
        coordinate=sample/max(len(sample)-1,1)
        pitch=np.exp(np.interp(coordinate,np.linspace(0,1,len(control)),control[:,-2])).clip(80,340)
        numerator[first:last]+=pitch*weights
        denominator[first:last]+=weights
    return np.cumsum(np.divide(numerator,denominator,out=np.full(count,145.),where=denominator>0)/repair.RATE)


def voiced_joins(tracks,spans):
    return [i for i,(a,b) in enumerate(zip(spans[:-1],spans[1:],strict=True))
            if a[1]==b[0] and min(tracks[i,-1,-1],tracks[i+1,0,-1])>=.6]


def smooth_voiced_joins(tracks,spans):
    result=tracks.copy()
    for i in voiced_joins(tracks,spans):
        common=(tracks[i,-1]+tracks[i+1,0])/2
        weights=np.array([.25,.55,.85])[:,None]
        result[i,-3:]=(1-weights)*tracks[i,-3:]+weights*common
        result[i+1,:3]=(1-weights[::-1])*tracks[i+1,:3]+weights[::-1]*common
    return result


class PersistentExcitation:
    def __init__(self,engine,tracks,spec,ordinal,mode):
        self.engine=engine
        windows=list(word_windows(spec["intervals"]))
        self.starts=iter(a for a,_,_,_ in windows)
        self.phase=trajectory(tracks,windows,spec["samples"])
        self.seed=SEED+ordinal*100
        self.carry_noise=mode!="carried-phase"
        self.frequencies=NOISE_HZ
        if mode in ("carried-phase-and-jittered-noise","continuous-controls"):
            bandwidth=NOISE_HZ[1]-NOISE_HZ[0]
            rng=np.random.default_rng(self.seed+19700)
            self.frequencies=NOISE_HZ+rng.uniform(-.48,.48,len(NOISE_HZ))*bandwidth

    def render(self,controls,count,phase_seed,*,resonant=True):
        absolute=next(self.starts)+np.arange(count)*repair.RATE/RATE
        phase=np.interp(absolute,np.arange(len(self.phase)),self.phase)
        return self.engine.render(controls,count,self.seed if self.carry_noise else phase_seed,
                                  resonant=resonant,phase_override=phase,
                                  noise_time=absolute/repair.RATE if self.carry_noise else None,
                                  noise_frequencies=self.frequencies)


def run(out,cohort):
    out.mkdir(parents=True,exist_ok=False)
    free=cohort=="prospective"
    if free:
        rows=load(ROOT/"prospective-scores-1/audio.json")
        extra=load(ROOT/"prospective-plan-1/extra-pronunciations.json")
        spec_by_uid={r["uid"]:dict(r,samples=r["intervals"][-1][-1]) for r in rows}
        baseline_arm="phone-base-text"
    else:
        rows=load(ROOT/"phoneme-highband-1/audio.json")
        extra={}
        saved=load(Path("artifacts/unified-model/word-clarity-1/fresh-50/candidates.json"))
        spec_by_uid={r["uid"]:r for r in saved}
        baseline_arm="phone-highband"
    engine=PhoneText(ROOT/"prospective-clock-1",extra)
    result=[]
    smoothed,total=0,0
    for ordinal,row in enumerate(rows):
        uid=row["uid"]
        spec=spec_by_uid[uid].copy()
        if not free:
            spec["samples"]=len(audio(row["files"]["say"]))
        words=repair.tokenise(spec["text"])
        low,_=engine.acoustic_tracks(words,spec["voice_index"],"phone-base")
        smoothed+=len(voiced_joins(low,spec["intervals"]))
        total+=len(spec["intervals"])-1
        baseline=audio(row["files"][baseline_arm])
        original=iter(low)
        base_low=sentence(engine.engine,spec,lambda _:next(original),ordinal)
        if free:
            previous,_=engine.render(row,ordinal,"phone-base")
            reference=baseline
        else:
            previous=base_low
            reference=audio(row["files"]["teacher-aligned"])
        pcm=np.rint(np.clip(previous,-1,1)*32767).astype(np.int16)
        if not np.array_equal(pcm,np.rint(reference*32768).astype(np.int16)):
            raise ValueError(f"Previously stored baseline no longer replays for {uid}")
        residual=baseline-base_low
        keys=("reference",baseline_arm) if free else ("recorded","say",baseline_arm)
        paths={k:row["files"][k] for k in keys}
        for mode in ARMS:
            tracks=smooth_voiced_joins(low,spec["intervals"]) if mode=="continuous-controls" else low
            engine_state=PersistentExcitation(engine.engine,tracks,spec,ordinal,mode)
            controls=iter(tracks)
            updated=sentence(engine_state,spec,lambda _:next(controls),ordinal)+residual
            if np.max(abs(updated))>=.999:
                raise ValueError(f"Changed excitation would clip {uid} {mode}")
            target=out/f"{uid}-{mode}.wav"
            repair.emit(target,updated)
            paths[mode]=str(target)
        result.append(dict(row,files=paths))
    save(out/"audio.json",result)
    prior=load(ROOT/"teacher-boundaries-1/protocol.json")
    save(out/"protocol.json",dict(cohort=cohort,cases=len(result),held_word_types=prior["held"],
         smoothed_joins=smoothed,total_joins=total,
         fixed="Same predicted phone controls and word boundaries until the explicit control-smoothing arm. "
               "The high-band residual is exactly the same across interventions before export quantization.",
         phase="Integrate one voiced phase over absolute phrase time and sample it in each overlapping word.",
         noise="Add a shared absolute noise clock and common seed, with a separate jittered frequency arm.",
         controls="Smooth only the low-band control traces at joins where both model endpoints are voiced.",
         new_training=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--cohort",choices=("prospective","matched"),required=True)
    args=parser.parse_args()
    run(args.out,args.cohort)
