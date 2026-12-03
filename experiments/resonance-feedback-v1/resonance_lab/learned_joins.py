"""Train boundary controls with and without cross-word phonetic context."""
import argparse
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np

from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import audio,load,save

from .boundary_training_plan import source_wave
from .experiment import infer,train
from .phone_feedback import gate_state
from .phone_text import PhoneText
from .word_production import BANK,FRAMES,frame_features,sentence

ROOT=Path("artifacts/resonance")
SEED=38129
BOUNDARY_FRAMES=6
FRACTIONS=np.linspace(0,1,FRAMES)
ARMS=("local-join","context-join")


def boundary_examples(engine,row,tracks):
    words=repair.tokenise(row["text"])
    spans=row["intervals"]
    symbol_ids={symbol:i for i,symbol in enumerate(engine.symbols)}
    table=np.eye(len(symbol_ids),dtype=np.float32)
    for index,(left,right) in enumerate(zip(spans[:-1],spans[1:],strict=True)):
        if left[1]!=right[0]:
            continue
        for word,opposite,ending in ((index,index+1,True),(index+1,index,False)):
            frames=np.arange(FRAMES-BOUNDARY_FRAMES,FRAMES) if ending else np.arange(BOUNDARY_FRAMES)
            reverse=np.arange(BOUNDARY_FRAMES) if ending else np.arange(BOUNDARY_FRAMES-1,-1,-1)
            phonemes=engine.lexicon[words[word]]
            neighbors=engine.lexicon[words[opposite]]
            own_phone=phonemes[-1] if ending else phonemes[0]
            next_phone=neighbors[0] if ending else neighbors[-1]
            start,stop=spans[word]
            own=tracks[word,frames]
            other=tracks[opposite,0 if ending else -1]
            scale=engine.low_scale
            own_input=(own-engine.low_center)/scale
            role=np.broadcast_to([float(ending),np.log((stop-start)/repair.RATE)],(len(frames),2))
            identity=np.broadcast_to(table[symbol_ids[own_phone]],(len(frames),len(symbol_ids)))
            neighbor=np.broadcast_to(table[symbol_ids[next_phone]],identity.shape)
            next_acoustics=np.broadcast_to((other-engine.low_center)/scale,own_input.shape)
            local=np.column_stack([own_input,role,reverse/(BOUNDARY_FRAMES-1),identity])
            context=np.column_stack([neighbor,next_acoustics])
            locations=start+(stop-start-1)*FRACTIONS[frames]
            yield word,frames,reverse,local,context,locations


def configure():
    extra=load(ROOT/"prospective-plan-1/extra-pronunciations.json")
    return PhoneText(ROOT/"prospective-clock-1",extra)


def train_models(timelines,out):
    out.mkdir(parents=True,exist_ok=False)
    engine=configure()
    prompts=load(timelines)
    held=set(load(ROOT/"teacher-boundaries-1/protocol.json")["held"])
    x,c,y=[],[],[]
    for row in prompts:
        words=repair.tokenise(row["text"])
        if set(words)&held:
            raise ValueError("Withheld word appears in boundary training")
        low,_=engine.acoustic_tracks(words,row["voice_index"],"phone-base")
        records=list(boundary_examples(engine,row,low))
        if not records:
            continue
        raw=repair.normalized(source_wave(row["reference"]))
        coordinates=np.concatenate([example[-1] for example in records])/max(len(raw)-1,1)
        measured=frame_features(raw,coordinates).reshape(len(records),BOUNDARY_FRAMES,-1)
        for i,(word,frames,_,local,context,_) in enumerate(records):
            x.append(local)
            c.append(context)
            y.append(np.clip((measured[i]-low[word,frames])/engine.low_scale,-3,3))
    local=np.concatenate(x).astype(np.float32)
    context=np.concatenate(c).astype(np.float32)
    targets=np.concatenate(y).astype(np.float32)
    normalizer={}
    losses={}
    for arm,content in (("local-join",np.zeros_like(context)),("context-join",context)):
        matrix=np.column_stack([local,content])
        mean,scale=matrix.mean(axis=0),matrix.std(axis=0).clip(min=.12)
        mx.random.seed(SEED)
        model=nn.Sequential(nn.Linear(matrix.shape[1],96),nn.GELU(),nn.Linear(96,64),
                            nn.GELU(),nn.Linear(64,targets.shape[1]))
        losses[arm]=train(model,(matrix-mean)/scale,targets,1800)
        model.save_weights(str(out/f"{arm}.safetensors"))
        normalizer[arm+"_mean"],normalizer[arm+"_scale"]=mean,scale
    np.savez(out/"normalization.npz",**normalizer)
    save(out/"training.json",dict(utterances=len(prompts),joined_boundaries=len(x)//2,frame_rows=len(targets),
         training_voices=sorted({row["voice_index"] for row in prompts}),losses=losses,
         seed=SEED,updates=1800,excluded_words=sorted(held),boundary_frames=BOUNDARY_FRAMES,
         normalization="Original corpus normalizer for acoustic targets and shared type-specific input scaling.",
         native_targets="Frames extracted on the original connected waveform, allowing analysis windows to span a real join."))


def render(weights,out,cohort):
    out.mkdir(parents=True,exist_ok=False)
    engine=configure()
    free=cohort=="prospective"
    if free:
        rows=load(ROOT/"prospective-scores-1/audio.json")
        specs={r["uid"]:dict(r,samples=r["intervals"][-1][-1]) for r in rows}
        fixed="phone-base-text"
    else:
        rows=load(ROOT/"phoneme-highband-1/audio.json")
        specs={r["uid"]:r for r in load(BANK/"fresh-50/candidates.json")}
        fixed="phone-highband"
    models={}
    with np.load(weights/"normalization.npz") as stats:
        for arm in ARMS:
            mean,scale=stats[arm+"_mean"],stats[arm+"_scale"]
            model=nn.Sequential(nn.Linear(len(mean),96),nn.GELU(),nn.Linear(96,64),
                                nn.GELU(),nn.Linear(64,len(engine.low_scale)))
            model.load_weights(str(weights/f"{arm}.safetensors"))
            models[arm]=model,mean,scale
    result=[]
    for ordinal,row in enumerate(rows):
        uid=row["uid"]
        spec=specs[uid].copy()
        if not free:
            spec["samples"]=len(audio(row["files"]["say"]))
        words=repair.tokenise(spec["text"])
        tracks,_=engine.acoustic_tracks(words,spec["voice_index"],"phone-base")
        base_seq=iter(tracks)
        base=sentence(engine.engine,spec,lambda _:next(base_seq),ordinal)
        wanted=audio(row["files"][fixed])
        if free:
            replay,_=engine.render(row,ordinal,"phone-base")
            expected=wanted
        else:
            replay=base
            expected=audio(row["files"]["teacher-aligned"])
        if not np.array_equal(np.rint(replay*32767).astype(np.int16),np.rint(expected*32768).astype(np.int16)):
            raise ValueError(f"Frozen baseline no longer replays for {uid}")
        baseline_residual=wanted-base
        paths={k:row["files"][k] for k in (("reference",fixed) if free else ("recorded","say",fixed))}
        examples=list(boundary_examples(engine,spec,tracks))
        for arm,(model,mean,scale) in models.items():
            controls=tracks.copy()
            for word,frames,reverse,local,context,_ in examples:
                inputs=np.column_stack([local,context if arm=="context-join" else np.zeros_like(context)])
                correction=infer(model,(inputs-mean)/scale)*engine.low_scale
                taper=(reverse/(BOUNDARY_FRAMES-1))[:,None]
                active=taper[:,0]>0
                proposal=gate_state(tracks[word,frames]+taper*correction)
                controls[word,frames[active]]=proposal[active]
            sequence=iter(controls)
            rendered=sentence(engine.engine,spec,lambda _:next(sequence),ordinal)+baseline_residual
            if np.max(abs(rendered))>=.999:
                raise ValueError(f"Clipping in {uid} {arm}")
            path=out/f"{uid}-{arm}.wav"
            repair.emit(path,rendered)
            paths[arm]=str(path)
        result.append(dict(row,files=paths,joined_boundaries=len(examples)//2))
    save(out/"audio.json",result)
    save(out/"protocol.json",dict(cohort=cohort,cases=len(result),held_word_types=load(ROOT/"teacher-boundaries-1/protocol.json")["held"],
         comparison="Both train on real adjacent words and use the same baseline acoustic features. The local arm masks "
                    "the neighboring phone and its predicted endpoint controls.",
         fixed="Only low-band controls in the six edge frames change. Pauses, timing, excitation algorithm and generated "
               "high-band residual are held fixed. No native waveform content enters either trained arm at inference."))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--training-timelines",type=Path)
    parser.add_argument("--weights",type=Path)
    parser.add_argument("--cohort",choices=("matched","prospective"))
    args=parser.parse_args()
    if args.training_timelines is not None:
        train_models(args.training_timelines,args.out)
    elif args.weights is not None and args.cohort is not None:
        render(args.weights,args.out,args.cohort)
    else:
        parser.error("Provide training timelines or a checkpoint directory and evaluation cohort")
