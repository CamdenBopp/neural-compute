"""Test whether reusable phoneme controls help on words held out of waveform training."""
import argparse
from collections import Counter
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair
from media_library import unified_speech_say_timing as timing

from .experiment import infer,save,train
from .word_production import AcousticProduction,BANK,FRAMES,TIMES,WIDTH,frame_features,sentence

LEXICON=Path("artifacts/unified-model/context-factorial-data/phonemes.json")
SEED=84529
CANDIDATE_HOLDOUT=("green","map","tree","coat","pack","gate","name","walk","book","road","read","cup",
                   "can","turn","put")


class Controller(nn.Module):
    def __init__(self, dim, recurrent):
        super().__init__()
        self.pre=nn.Sequential(nn.Linear(dim,56),nn.GELU())
        self.recurrence=nn.GRU(56,44) if recurrent else nn.Sequential(nn.Linear(56,64),nn.GELU(),nn.Linear(64,44))
        self.readout=nn.Sequential(nn.Linear(44,64),nn.GELU(),nn.Linear(64,WIDTH+3))

    def __call__(self, frames):
        return self.readout(self.recurrence(self.pre(frames)))


def select_holdout(lexicon):
    usage=Counter(p for phones in lexicon.values() for p in set(phones))
    chosen=[]
    for word in CANDIDATE_HOLDOUT:
        phones=set(lexicon[word])
        if all(usage[p]>2 for p in phones):
            chosen.append(word)
            usage.subtract(phones)
        if len(chosen)==8:
            break
    assert len(chosen)>=6
    return set(chosen)


def features(lexicon,symbols,voices,voice,text_neighbors,context,edges=None):
    previous,current,following=text_neighbors
    phones=lexicon[current]
    head=lexicon.get(previous,["#"])[-1] if context else "#"
    tail=lexicon.get(following,["#"])[0] if context else "#"
    extended=[head,*phones,tail]
    if edges is None:
        coordinate=TIMES*(len(phones)-1e-5)
        phone=np.floor(coordinate).astype(int)
        local=coordinate-phone
    else:
        edges=np.asarray(edges)
        clock=np.arange(FRAMES)
        phone=np.searchsorted(edges[1:],clock,side="right").clip(0,len(phones)-1)
        local=(clock-edges[phone])/np.maximum(edges[phone+1]-edges[phone]-1,1)
    symbols_ids={x:i for i,x in enumerate(symbols)}
    tags=np.eye(len(symbols))[[symbols_ids[p] for p in extended]]
    voice_code=np.repeat(np.eye(len(voices))[voices.index(voice)][None],FRAMES,axis=0)
    return np.column_stack([tags[phone],tags[phone+1],tags[phone+2],voice_code,
                            TIMES,local,local**2,np.repeat(len(phones)/9,FRAMES)]).astype(np.float32)


def run(out):
    out.mkdir(exist_ok=False)
    mx.random.seed(SEED)
    lexicon=speech.load(LEXICON)
    held=select_holdout(lexicon)
    symbols=sorted({"#",*(p for units in lexicon.values() for p in units)})
    samples=connected.samples(BANK/"connected-word-bank")
    voices=sorted(speech.load(BANK/"voices.json"))
    carriers=speech.load(BANK/"connected-word-bank/manifest.json")["word_carriers"]
    x_context,x_masked,truth = [],[],[]
    for (voice,word),pcm in sorted(samples.items()):
        if word in held:
            continue
        text,i = carriers[word]
        words=repair.tokenise(text)
        neighbors=tuple(words[i-1:i+2])
        x_context.append(features(lexicon,symbols,voices,voice,neighbors,True))
        x_masked.append(features(lexicon,symbols,voices,voice,neighbors,False))
        truth.append(frame_features(timing.trim_unit(pcm)))
    truth=np.asarray(truth)
    mean=truth.mean(axis=(0,1))
    scale=truth.std(axis=(0,1)).clip(min=.08)
    models={}
    for arm,array,recurrent in (("within-word",x_masked,False),
                                ("with-context",x_context,False),
                                ("recurrent-context",x_context,True)):
        x=np.asarray(array)
        n=Controller(x.shape[-1],recurrent)
        loss=train(n,x,(truth-mean)/scale,1100 if recurrent else 1550,lr=.0022)
        n.save_weights(str(out/(arm+".safetensors")))
        models[arm]=n
        print(arm,"training descriptor objective",round(loss,5),flush=True)
    np.savez(out/"normalization.npz",center=mean,scale=scale)
    engine=AcousticProduction()
    sentences=[]
    choices=speech.load(BANK/"fresh-50/candidates.json")
    chosen=[r for r in choices if set(repair.tokenise(r["text"])) & held][:20]
    for ordinal,row in enumerate(chosen):
        words=repair.tokenise(row["text"])
        voice=row["voice_index"]
        padded=["#",*words,"#"]
        result=dict(uid=row["uid"],text=row["text"],voice=row["voice"],group=row["group"],
                    held_words=[w for w in words if w in held],intervals=row["intervals"],
                    files={"say":row["reference"],"recorded":row["files"][row["plans"]["connected"]]})
        for arm,n in models.items():
            sequence=np.stack([features(lexicon,symbols,voices,voice,tuple(padded[i:i+3]),
                                       arm!="within-word") for i in range(len(words))])
            prediction=iter(infer(n,sequence)*scale+mean)
            y=sentence(engine,row,lambda _:next(prediction),ordinal)
            file=out/f'{row["uid"]}-{arm}.wav'
            repair.emit(file,y)
            result["files"][arm]=str(file)
        sentences.append(result)
    save(out/"audio.json",sentences)
    save(out/"protocol.json",dict(held_word_types=sorted(held),training_recordings=len(truth),sentences=len(chosen),
          phases="Equal phoneme regions within each known timing slot. The model learns acoustic trajectories from recordings; durations within the word are approximated and were not independently aligned.",
          context="Compare same dense architecture with outside-word phone context on and off, plus a recurrent arm.",
          local_lexicon=str(LEXICON),tts_inference_calls=0,waveform_lookups_in_neural_inference=0))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    run(p.parse_args().out)
