"""Human-recording analysis/resynthesis with a learned low-rank articulation basis."""
import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read
from scipy.linalg import svd
from scipy.signal import resample_poly
from math import gcd

from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import save
from .operator import RATE
from .word_production import AcousticProduction, frame_features

BASE=Path("artifacts/source_filter")


def source_audio(path):
    rate,pcm=read(path)
    if pcm.ndim>1:
        pcm=pcm.astype(np.float32).mean(axis=-1)
    # Both registered corpora use 16-bit source material.
    pcm=pcm.astype(np.float64)/32768
    divisor=gcd(rate,repair.RATE)
    resampled=resample_poly(pcm,repair.RATE//divisor,rate//divisor)
    return repair.normalized(resampled)


def register():
    root=BASE/"lj-limited-1"
    train_cases=[]
    test=[]
    for row in speech.load(root/"plan.json"):
        target=root/"recordings"/(row["id"]+".wav")
        if row["split"]=="train":
            train_cases.append(target)
        elif target.is_file():
            test.append(dict(uid=row["id"],text=row["text"],source="LJ Speech reserved utterance",path=str(target)))
    lodore=BASE/"linda-lodore"
    unseen=[r for r in speech.load(lodore/"manifest.json") if r["split"]=="test"]
    for row in unseen[:3]:
        test.append(dict(uid=Path(row["clip"]).stem,text=row["text"],source="Lodore reserved chapter",path=str(lodore/"clips"/row["clip"])))
    assert len(train_cases)>=20 and len(test)>=6
    return train_cases,test


def frames(signal):
    return frame_features(signal,np.linspace(0,1,max(2,round(len(signal)/repair.RATE*200))))


def run(out):
    out.mkdir(exist_ok=False)
    training,held=register()
    raw=np.concatenate([frames(source_audio(f)) for f in training]).astype(np.float32)
    mean=raw.mean(axis=0)
    scale=raw.std(axis=0).clip(min=.08)
    _,singular,directions=svd((raw-mean)/scale,full_matrices=False,lapack_driver="gesdd")
    basis=directions[:14]
    np.savez(out/"human-control-basis.npz",mean=mean,scale=scale,basis=basis)
    synth=AcousticProduction()
    result=[]
    for i,row in enumerate(held):
        reference=source_audio(row["path"])
        observed=frames(reference)
        compressed=((observed-mean)/scale)@basis.T
        decoded=(compressed@basis)*scale+mean
        ref_file=out/f'{row["uid"]}-reference.wav'
        repair.emit(ref_file,reference)
        files={"human":str(ref_file)}
        for arm,controls in (("descriptor_oracle",observed),("learned_basis_14",decoded)):
            native=synth.render(controls,round(len(reference)*RATE/repair.RATE),1003+i)
            pcm=resample_poly(native,11025,8192)
            pcm=np.pad(pcm,(0,max(0,len(reference)-len(pcm))))[:len(reference)]
            target=out/f'{row["uid"]}-{arm}.wav'
            repair.emit(target,repair.normalized(pcm))
            files[arm]=str(target)
        result.append(dict(row,files=files,group=row["source"],voice="Linda Johnson",
            normalized_descriptor_rmse=float(np.sqrt(np.mean(((decoded-observed)/scale)**2)))))
        print(row["uid"],row["source"],flush=True)
    save(out/"audio.json",result)
    save(out/"protocol.json",dict(training_utterances=[str(f) for f in training],
        variance=float(np.sum(singular[:14]**2)/np.sum(singular**2)),rank=14,teacher_is_human=True,
        external_tts_calls=0,limits="Analysis-resynthesis. A human input supplies acoustic control estimates and durations. "
        "No waveform/phase is copied to the derived arms. No text-only claim. Same speaker across books.",
        sources=["https://keithito.com/LJ-Speech-Dataset/","https://librivox.org/lodore-by-mary-wollstonecraft-shelley/"]))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    run(cli.parse_args().out)
