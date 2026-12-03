"""Try acoustically estimated phone durations against the equal-time phoneme baseline."""
import argparse
from collections import defaultdict
from pathlib import Path

import mlx.core as mx
import numpy as np

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair
from media_library import unified_speech_say_timing as timing

from .experiment import infer,save,train
from .phoneme_production import Controller,LEXICON,SEED,features
from .word_production import AcousticProduction,BANK,FRAMES,WIDTH,frame_features,sentence


def align(observed, predicted, number):
    edges=np.floor(np.linspace(0,FRAMES,number+1)).astype(int)
    weights=np.r_[np.ones(WIDTH),.28,.15,.6]
    # Permit each boundary to move several frames, and optimize order jointly.
    possible=[[0]]+[range(max(2*i,pos-5),min(FRAMES-2*(number-i),pos+5)+1)
                   for i,pos in enumerate(edges[1:-1],1)]+[[FRAMES]]
    costs={0:(0,[0])}
    for i in range(number):
        prototype=predicted[edges[i]:edges[i+1]]
        template={}
        for a in costs:
            for b in possible[i+1]:
                width=b-a
                if width<2 or width in template:
                    continue
                template[width]=np.array([np.interp(np.linspace(0,1,width),np.linspace(0,1,len(prototype)),c)
                                          for c in prototype.T]).T
        new={}
        for b in possible[i+1]:
            best=None
            for a,(cost,path) in costs.items():
                width=b-a
                if width<2:
                    continue
                residual=(observed[a:b]-template[width])**2
                score=cost+float((residual*weights).mean(axis=1).sum())+.013*(width-(FRAMES/number))**2
                if best is None or score<best[0]:
                    best=(score,[*path,b])
            if best is not None:
                new[b]=best
        costs=new
    return np.array(costs[FRAMES][1])


def run(out):
    out.mkdir(exist_ok=False)
    mx.random.seed(SEED)
    base=Path("artifacts/resonance/phoneme-production-1")
    original=speech.load(base/"audio.json")
    held=set(speech.load(base/"protocol.json")["held_word_types"])
    lexicon=speech.load(LEXICON)
    symbols=sorted({"#",*(p for phones in lexicon.values() for p in phones)})
    parts=connected.samples(BANK/"connected-word-bank")
    voices=sorted(speech.load(BANK/"voices.json"))
    corpus=[(voice,word,timing.trim_unit(pcm)) for (voice,word),pcm in sorted(parts.items()) if word not in held]
    initial=np.asarray([features(lexicon,symbols,voices,v,("#",w,"#"),False)
                        for v,w,_ in corpus])
    teacher=np.asarray([frame_features(x) for _,_,x in corpus])
    norm=np.load(base/"normalization.npz")
    target=(teacher-norm["center"])/norm["scale"]
    first=Controller(initial.shape[-1],False)
    first.load_weights(str(base/"within-word.safetensors"))
    predicted=infer(first,initial)
    new_features=[]
    lengths=defaultdict(list)
    for i,(voice,word,_) in enumerate(corpus):
        phones=lexicon[word]
        cuts=align(target[i],predicted[i],len(phones))
        for p,n in zip(phones,np.diff(cuts)):
            lengths[p].append(n*len(phones)/FRAMES)
        new_features.append(features(lexicon,symbols,voices,voice,("#",word,"#"),False,cuts))
    prior={p:float(np.median(xs)) for p,xs in lengths.items()}
    net=Controller(initial.shape[-1],False)
    net.load_weights(str(base/"within-word.safetensors"))
    loss=train(net,np.asarray(new_features),target,1000,lr=.0011)
    net.save_weights(str(out/"aligned-phonemes.safetensors"))
    save(out/"phone_duration_prior.json",prior)
    print("Alignment-derived phone durations",len(prior),"symbols; trajectory loss",round(loss,5),flush=True)
    synthesizer=AcousticProduction()
    fresh={r["uid"]:r for r in speech.load(BANK/"fresh-50/candidates.json")}
    records=[]

    def guess_edges(phones):
        # The duration prior is learned only from the non-held recordings.
        weights=np.array([prior[p] for p in phones])
        units=2+weights/weights.sum()*(FRAMES-2*len(phones))
        return np.r_[0,np.rint(np.cumsum(units)).astype(int)]

    for i,item in enumerate(original):
        row=fresh[item["uid"]]
        voice=row["voice_index"]
        words=repair.tokenise(row["text"])
        frames=[]
        for word in words:
            frames.append(features(lexicon,symbols,voices,voice,("#",word,"#"),False,
                                   guess_edges(lexicon[word])))
        controls=iter(infer(net,np.asarray(frames))*norm["scale"]+norm["center"])
        wave=sentence(synthesizer,row,lambda _:next(controls),i)
        file=out/f'{row["uid"]}-aligned-phonemes.wav'
        repair.emit(file,wave)
        records.append(dict(item,files={"say":item["files"]["say"],"recorded":item["files"]["recorded"],
                                         "aligned-phonemes":str(file)}))
    save(out/"audio.json",records)
    save(out/"protocol.json",dict(held_words=sorted(held),cases=len(records),
        model="Within-word controller initialized from previous run. One monotonic alignment pass changes within-word phone durations. "
        "A learned per-phone duration prior produces alignments for withheld words. Recorded phoneme timing is not manually annotated.",
        descriptor_loss=loss,tts_calls_at_inference=0,waveform_lookups_at_inference=0))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    run(p.parse_args().out)
