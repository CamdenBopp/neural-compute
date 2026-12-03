"""Synthesize known words from learned timing and control weights without a reference signal."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import save
from .word_production import AcousticProduction,BANK,sentence


def loaded():
    checkpoint=Path(speech.load(BANK/"protocol.json")["checkpoint"])
    vocabulary,inventory,network=speech.speech_model(checkpoint)
    trajectory=Path("artifacts/resonance/trajectory-1/trajectory-96.npz")
    with np.load(trajectory) as z:
        voices=list(map(int,z["voices"]))
        words=list(map(str,z["vocabulary"]))
        codes=(z["codes"]@z["directions"]).reshape(len(voices)*len(words),*z["mean"].shape)*z["scale"]+z["mean"]
    controls=dict(zip(((voice,word) for voice in voices for word in words),codes))
    return vocabulary,inventory,network,controls


def produce(engine,components,text,voice,ordinal):
    vocab,_,network,controls=components
    _,timing=speech.predict(network,vocab,text,voice)
    lengths=np.maximum(np.rint(np.clip(timing,.06,1.4)*repair.RATE).astype(int),330)
    cumulative=np.r_[0,np.cumsum(lengths)]
    row=dict(text=text,voice_index=voice,intervals=list(zip(cumulative[:-1],cumulative[1:])),samples=int(cumulative[-1]))
    signal=sentence(engine,row,lambda word:controls[voice,word],ordinal)
    return signal,lengths.tolist()


def run(out):
    out.mkdir(exist_ok=False)
    engine=AcousticProduction()
    components=loaded()
    prior=speech.load(Path("artifacts/resonance/trajectory-1/audio.json"))
    voices={r["uid"]:r["voice_index"] for r in speech.load(BANK/"fresh-50/prompts.json")}
    result=[]
    for index,row in enumerate(prior):
        uid=row["uid"]
        wave,durations=produce(engine,components,row["text"],voices[uid],index)
        path=out/f"{uid}-free.wav"
        repair.emit(path,wave)
        result.append(dict(uid=uid,text=row["text"],voice=row["voice"],group=row["group"],
                           files={"free":str(path)},durations=durations,
                           reference_audio_for_scoring_only=row["files"]["say"]))
    save(out/"audio.json",result)
    save(out/"protocol.json",dict(n=len(prior),external_tts_calls=0,reference_waveforms_in_inference=0,
      learned_duration="Existing named-voice split checkpoint. Its spectra are unused.",
      learned_waveform="Rank-96 corpus-derived acoustic basis, existing learned oscillator and shared resonance kernel.",
      scope="57 known whole words, eight existing voice codes. No target word boundaries or waveform at inference."))


def generate(text,voice,dest):
    components=loaded()
    _,inventory,_,controls=components
    selected=next((i for i,row in enumerate(inventory) if row["name"]==voice),None)
    if selected is None or any((selected,w) not in controls for w in repair.tokenise(text)):
        raise ValueError("Use a supported conversational voice and words from the existing vocabulary")
    wave,_=produce(AcousticProduction(),components,text,selected,0)
    repair.emit(dest,wave)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    p.add_argument("--text")
    p.add_argument("--voice")
    args=p.parse_args()
    if args.text and args.voice:
        generate(args.text,args.voice,args.out)
    else:
        run(args.out)
