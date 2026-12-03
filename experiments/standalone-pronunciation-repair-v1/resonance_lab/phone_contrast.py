"""Embed a planted consonant replacement in a generated phrase and repair its controls."""
import argparse
from pathlib import Path

import mlx.nn as nn
import numpy as np

from media_library.unified_speech_word_repair import emit, tokenise
from media_library.unified_speech_strategy import load, save

from .experiment import infer
from .highband_release import POSITIONS, extend
from .phone_feedback import AMP, PHONES, features, gate_state, render, resize
from .phone_text import PhoneText
from .phoneme_highband import interpolate
from .teacher_boundaries import prior_edges
from .word_production import TIMES, sentence

ROOT = Path("artifacts/resonance")


class Repair:
    def __init__(self, folder, engine):
        self.engine = engine
        with np.load(folder/"normalization.npz") as data:
            self.center = data["controls_mean"]
            self.scale = data["controls_scale"]
            self.obs_mean = data["observation_mean"]
            self.obs_scale = data["observation_scale"]
        self.observer = nn.Sequential(nn.Linear(len(self.obs_mean),72),nn.GELU(),nn.Linear(72,48),
                                      nn.GELU(),nn.Linear(48,len(PHONES)))
        self.observer.load_weights(str(folder/"observer.safetensors"))
        size = len(PHONES)+self.center.size+len(self.obs_mean)
        self.controllers = {}
        for name, file in (("closed-loop","correction"),("state-only","state-only")):
            net = nn.Sequential(nn.Linear(size,112),nn.GELU(),nn.Linear(112,80),
                                nn.GELU(),nn.Linear(80,self.center.size))
            net.load_weights(str(folder/f"{file}.safetensors"))
            self.controllers[name] = net

    def apply(self, state, expected, seed, mode):
        model = self.controllers[mode]
        identity = np.eye(len(PHONES),dtype=np.float32)[PHONES.index(expected)]
        listening = mode=="closed-loop"

        def observe(value):
            return (features(render(self.engine,value,seed))-self.obs_mean)/self.obs_scale

        def chance(raw):
            logits=infer(self.observer,raw[None,:])[0]
            likelihood=np.exp(logits-logits.max())
            return float(likelihood[PHONES.index(expected)]/likelihood.sum())

        current=state.copy()
        raw=observe(current) if listening else np.zeros_like(self.obs_mean)
        trace=[chance(raw)] if listening else []
        for _ in range(3):
            input_=np.r_[identity,((current-self.center)/self.scale).ravel(),raw]
            action=infer(model,input_[None,:])[0].reshape(current.shape)*self.scale
            proposal=gate_state(current+AMP*action)
            if listening:
                measured=observe(proposal)
                if chance(measured)>chance(raw):
                    current,raw=proposal,measured
                trace.append(chance(raw))
            else:
                current=proposal
        return current,trace


def synthesize(engine,spec,low,high,ordinal):
    words=tokenise(spec["text"])
    sequence=iter(low)
    wave=sentence(engine.engine,spec,lambda _:next(sequence),ordinal)
    voice=spec["voice_index"]
    tracks={(voice,w):interpolate(row,TIMES,POSITIONS) for w,row in zip(words,high,strict=True)}
    return extend(wave,spec["intervals"],words,voice,tracks,ordinal)


def run(plan,out,repair_enabled=True):
    out.mkdir(parents=True,exist_ok=False)
    engine=PhoneText(ROOT/"prospective-clock-1",load(plan/"extra-pronunciations.json"))
    repair=Repair(ROOT/"phone-feedback-2",engine.engine) if repair_enabled else None
    output=[]
    for ordinal,row in enumerate(load(plan/"prompts.json")):
        voice=row["voice_index"]
        intended,intervals=engine.render(row,ordinal,"phone-targeted")
        altered=dict(row,text=row["alternate_text"],intervals=intervals,samples=intervals[-1][-1])
        wrong_words=tokenise(altered["text"])
        low,high=engine.acoustic_tracks(wrong_words,voice,"phone-targeted")
        sounds={"intended":intended,"planted":synthesize(engine,altered,low,high,ordinal)}
        expected=engine.lexicon[row["word"]][row["changed_phone"]]
        traces={}
        if repair is not None and expected in PHONES:
            zones=prior_edges(engine.lexicon[row["alternate"]],engine.prior)
            first,last=zones[row["changed_phone"]:row["changed_phone"]+2]
            initial=resize(low[-1,first:last])
            for mode in ("state-only","closed-loop"):
                state,trace=repair.apply(initial,expected,91000+ordinal,mode)
                repaired=interpolate(state,np.linspace(0,1,len(state)),np.linspace(0,1,last-first))
                result=low.copy()
                # Keep boundary frames partly tied to the planted trajectory to reduce discontinuity.
                weight=np.ones(last-first)
                weight[[0,-1]]=.5
                result[-1,first:last]=(1-weight[:,None])*result[-1,first:last]+weight[:,None]*repaired
                sounds[mode]=synthesize(engine,altered,result,high,ordinal)
                traces[mode]=trace
        paths={}
        for arm,wave in sounds.items():
            path=out/f"{row['uid']}-{arm}.wav"
            emit(path,wave)
            paths[arm]=str(path)
        output.append(dict(row,files=paths,intervals=intervals,acoustic_observer_trace=traces))
    save(out/"audio.json",output)
    save(out/"protocol.json",dict(cases=len(output),repair_cases=sum("closed-loop" in row["files"] for row in output),
         target="Minimal-pair phone ID. Timing is predicted from the intended text and frozen across the alternatives.",
         patch="A correction changes the low-band control trajectory over one estimated phone span. "
               "The rest of the control trajectory and the planted upper-band controls stay fixed.",
         inference_tts_calls=0,reference_waveform_access=False,
         limitation="Planted contrasts in short generated phrases with a fixed prefix. The controller was trained on isolated "
                    "phoneme segments and is applied to the changed section of a whole-word control trajectory."))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--no-repair",action="store_true")
    args=parser.parse_args()
    run(args.plan,args.out,not args.no_repair)
