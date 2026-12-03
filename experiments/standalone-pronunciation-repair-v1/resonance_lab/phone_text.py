"""Synthesize a phone-conditioned sentence with a separately learned word clock."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import load,save

from .experiment import infer
from .highband_release import POSITIONS,extend
from .phoneme_highband import interpolate
from .phoneme_production import Controller,LEXICON,features
from .teacher_boundaries import prior_edges
from .word_production import AcousticProduction,BANK,TIMES,sentence
import mlx.nn as nn

ROOT=Path("artifacts/resonance")
LOW=ROOT/"teacher-boundaries-1"
HIGH=ROOT/"phoneme-highband-1"
TARGETED=ROOT/"context-training-1"


def duration_features(phones,voice,symbols,voices):
    counts=np.zeros(len(symbols),dtype=np.float32)
    for phone in phones:
        counts[symbols.index(phone)]+=1
    speaker=np.eye(len(voices),dtype=np.float32)[voices.index(voice)]
    return np.r_[1,counts,speaker]


def fit_duration(out):
    out.mkdir(parents=True,exist_ok=False)
    lexicon=load(LEXICON)
    audit=load(LOW/"donor-audit.json")
    accepted=set(audit["accepted"])
    held=set(audit["held"])
    if accepted&held:
        raise ValueError("Held word in the clock fit")
    voices=sorted(load(BANK/"voices.json"))
    symbols=sorted({"#",*(p for entries in lexicon.values() for p in entries)})
    rows=[]
    seconds=[]
    for (voice,word),audio in sorted(connected.samples(BANK/"connected-word-bank").items()):
        if word in accepted:
            rows.append(duration_features(lexicon[word],voice,symbols,voices))
            seconds.append(len(timing.trim_unit(audio))/repair.RATE)
    x=np.asarray(rows)
    log_seconds=np.log(seconds)
    regularization=1.0
    ridge=np.eye(x.shape[1])*regularization
    ridge[0,0]=0
    weights=np.linalg.solve(x.T@x+ridge,x.T@log_seconds)
    np.savez(out/"duration.npz",weights=weights,voices=voices,symbols=symbols)
    save(out/"protocol.json",dict(training_words=sorted(accepted),excluded_words=sorted(held),
         fit_clips=len(rows),training_duration_mae_seconds=float(np.mean(abs(np.exp(x@weights)-seconds))),
         learned_clock="Ridge regression on log trimmed word duration, with phone counts and speaker effects.",
         scheduling="Concatenate predicted active word spans, with no recording-dependent pauses."))


class PhoneText:
    def __init__(self,clock,extra):
        original=load(LEXICON)
        if set(original)&set(extra):
            raise ValueError("Extra pronunciations must add new word spellings")
        self.lexicon=original|extra
        with np.load(clock/"duration.npz") as data:
            self.clock=data["weights"]
            self.voices=data["voices"].tolist()
            self.symbols=data["symbols"].tolist()
        if self.symbols!=sorted({"#",*(p for entries in original.values() for p in entries)}):
            raise ValueError("Duration and acoustic checkpoints use different phone inventories")
        self.prior=load(LOW/"duration-prior.json")
        size=3*len(self.symbols)+len(self.voices)+4
        initial=Controller(size,False)
        initial.load_weights(str(LOW/"teacher-aligned.safetensors"))
        targeted=Controller(size,False)
        targeted.load_weights(str(TARGETED/"targeted-contexts.safetensors"))
        self.low={"phone-base":initial,"phone-targeted":targeted}
        self.high=nn.Sequential(nn.Linear(size,64),nn.GELU(),nn.Linear(64,64),nn.GELU(),nn.Linear(64,3))
        self.high.load_weights(str(HIGH/"phone-highband.safetensors"))
        with np.load(LOW/"normalization.npz") as z:
            self.low_center,self.low_scale=z["center"],z["scale"]
        with np.load(HIGH/"phone-highband-normalization.npz") as z:
            self.high_center,self.high_scale=z["center"],z["scale"]
        self.engine=AcousticProduction()

    def acoustic_tracks(self,words,voice,arm,*,phone_edges=None):
        phone_edges = {} if phone_edges is None else phone_edges
        phones=[self.lexicon[w] for w in words]
        design=np.asarray([features(self.lexicon,self.symbols,self.voices,voice,("#",word,"#"),False,
                                  phone_edges[word] if word in phone_edges else prior_edges(seq,self.prior))
                           for word,seq in zip(words,phones,strict=True)])
        low=infer(self.low[arm],design)*self.low_scale+self.low_center
        high=np.clip(infer(self.high,design)*self.high_scale+self.high_center,np.log(1e-4),0)
        return low,high

    def render(self,row,ordinal,arm,*,reference_intervals=False):
        voice=row["voice_index"]
        words=repair.tokenise(row["text"])
        if voice not in self.voices or not words or any(w not in self.lexicon for w in words):
            raise ValueError("Provide a supported voice code and registered pronunciations")
        phones=[self.lexicon[w] for w in words]
        if any(p not in self.symbols for seq in phones for p in seq):
            raise ValueError("An input pronunciation contains an unsupported phone")
        if reference_intervals:
            spec=row
        else:
            x=np.stack([duration_features(seq,voice,self.symbols,self.voices) for seq in phones])
            total=np.r_[0,np.cumsum(np.rint(np.clip(np.exp(x@self.clock),.065,1.0)*repair.RATE).astype(int))]
            spec=dict(text=row["text"],intervals=list(zip(total[:-1].tolist(),total[1:].tolist())),samples=int(total[-1]))
        low,high=self.acoustic_tracks(words,voice,arm)
        state=iter(low)
        wave=sentence(self.engine,spec,lambda _:next(state),ordinal)
        lookup={(voice,word):interpolate(value,TIMES,POSITIONS) for word,value in zip(words,high,strict=True)}
        wave=extend(wave,spec["intervals"],words,voice,lookup,ordinal)
        return wave,spec["intervals"]


def render(plan,clock,out,timed=False):
    out.mkdir(parents=True,exist_ok=False)
    source=load(plan/("timed-control.json" if timed else "prompts.json"))
    extra=load(plan/"extra-pronunciations.json")
    engine=PhoneText(clock,extra)
    result=[]
    for ordinal,row in enumerate(source):
        arms=("phone-base",) if timed else ("phone-base","phone-targeted")
        files={}
        for arm in arms:
            key=f"{arm}-timed" if timed else f"{arm}-text"
            signal,intervals=engine.render(row,ordinal,arm,reference_intervals=timed)
            path=out/f"{row['uid']}-{key}.wav"
            repair.emit(path,signal)
            files[key]=str(path)
        result.append(dict(row,files=files,intervals=intervals))
    save(out/"audio.json",result)
    save(out/"protocol.json",dict(cases=len(result),reference_audio_read=False,
         supplied_recording_intervals=timed,inference_calls_to_tts=0,extra_words=sorted(extra),
         architecture="Registered pronunciation input, learned low-band phone renderer, learned upper-band noise envelope."))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--plan",type=Path)
    parser.add_argument("--clock",type=Path)
    parser.add_argument("--timed",action="store_true")
    parser.add_argument("--text")
    parser.add_argument("--voice-id",type=int)
    parser.add_argument("--pronunciations",type=Path)
    parser.add_argument("--arm",choices=("phone-base","phone-targeted"),default="phone-base")
    args=parser.parse_args()
    if args.text is not None:
        if args.clock is None or args.voice_id is None or args.plan is not None or args.timed:
            parser.error("Provide --clock and --voice-id for direct text synthesis")
        extra=load(args.pronunciations) if args.pronunciations else {}
        engine=PhoneText(args.clock,extra)
        waveform,_=engine.render(dict(text=args.text,voice_index=args.voice_id),0,args.arm)
        args.out.parent.mkdir(parents=True,exist_ok=True)
        repair.emit(args.out,waveform)
    elif args.plan is None and args.clock is None:
        fit_duration(args.out)
    elif args.plan is not None and args.clock is not None:
        render(args.plan,args.clock,args.out,args.timed)
    else:
        parser.error("Provide both --plan and --clock for rendering")
