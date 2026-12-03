"""Test whether a learned low-rank acoustic trajectory preserves recorded-word detail."""
import argparse
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.linalg import svd

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .word_production import AcousticProduction, BANK, materials, sentence
from .experiment import save

RANKS=(16,96)


def fit(lookup,vocab,voices):
    keys=[(v,w) for v in voices for w in vocab]
    block=np.stack([lookup[k] for k in keys]).astype(np.float32)
    mean=block.mean(axis=0)
    scale=block.reshape(-1,block.shape[-1]).std(axis=0).clip(min=.06)
    x=((block-mean)/scale).reshape(len(block),-1)
    left,singular,right=svd(x,full_matrices=False,lapack_driver="gesdd")
    return keys,mean,scale,left,singular,right,block


def run(out):
    out.mkdir(exist_ok=False)
    start=perf_counter()
    base=Path("artifacts/resonance/matched-word-1")
    vocabulary,_=repair.inventory()
    voices=sorted(speech.load(BANK/"voices.json"))
    clips=connected.samples(BANK/"connected-word-bank")
    descriptors=materials(clips,voices,vocabulary)[2]
    keys,mean,scale,left,singular,right,teacher=fit(descriptors,vocabulary,voices)
    render=AcousticProduction()
    stats={}
    restored={}
    for rank in RANKS:
        codes=left[:,:rank]*singular[None,:rank]
        directions=right[:rank]
        file=out/f"trajectory-{rank}.npz"
        np.savez_compressed(file,codes=codes,directions=directions,mean=mean,scale=scale,
                            voices=np.array(voices),vocabulary=np.array(vocabulary))
        with np.load(file) as bank:
            prediction=(bank["codes"] @ bank["directions"]).reshape(teacher.shape)*bank["scale"]+bank["mean"]
        restored[rank]=dict(zip(keys,prediction))
        stats[rank]=dict(controls=int(codes.size+directions.size+mean.size+scale.size),
                         bytes=file.stat().st_size,descriptor_rmse=float(np.sqrt(np.mean((prediction-teacher)**2))),
                         retained_variance=float(np.sum(singular[:rank]**2)/np.sum(singular**2)))
    original=speech.load(base/"audio.json")
    fresh={r["uid"]:r for r in speech.load(BANK/"fresh-50/candidates.json")}
    rows=[]
    for i,item in enumerate(original):
        row=fresh[item["uid"]]
        voice=row["voice_index"]
        files=dict(item["files"])
        for rank in RANKS:
            wave=sentence(render,row,lambda word:restored[rank][voice,word],i)
            dest=out/f'{row["uid"]}-rank-{rank}.wav'
            repair.emit(dest,wave)
            files[f"rank-{rank}"]=str(dest)
        rows.append(dict(item,files=files))
        if i%6==5: print(i+1,"/",len(original),"trajectory-codec comparisons",flush=True)
    save(out/"audio.json",rows)
    save(out/"protocol.json",dict(ranks=stats,elapsed_seconds=perf_counter()-start,examples=len(keys),
      waveform_samples_in_model=0,learned_representation="SVD of normalized time-frequency control trajectories. The fixed-word index selects learned coefficients. The shared sine and resonance weights render them. No waveform phase is used for training.",
      heldout="Same sentence text, timing, voice, sample rate and shared synthesis as the neural/recorded comparison. Word types appeared in training."))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    run(cli.parse_args().out)
