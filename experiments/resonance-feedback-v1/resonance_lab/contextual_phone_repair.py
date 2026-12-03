"""Train control repair while listening to the whole generated word."""
import argparse
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from scipy.signal import resample_poly

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import load, save

from .experiment import infer, train
from .phone_contrast import synthesize
from .phone_feedback import PHONES, POINTS, TEST_VOICES, gate_state, resize
from .phone_text import PhoneText
from .phoneme_production import LEXICON
from .phoneme_highband import interpolate
from .teacher_boundaries import prior_edges, teacher_donors, transferred_edges
from .word_production import AcousticProduction, BANK, FRAMES, RATE, frame_features

ROOT = Path("artifacts/resonance")
SEED = 70639
GAIN = .6
PASSES = 3


def observe(engine, tracks, span, samples, seed):
    word = engine.render(tracks, max(200, round(samples*RATE/repair.RATE)), seed)
    word = resample_poly(word,repair.RATE,RATE)
    a,b = span
    positions = np.linspace(max(0,a-2),min(FRAMES-1,b+1),POINTS)/(FRAMES-1)
    return frame_features(word,positions).astype(np.float32).ravel()


def replace(word, span, gesture):
    start,stop = span
    result = word.copy()
    frames = interpolate(gesture,np.linspace(0,1,len(gesture)),np.linspace(0,1,stop-start))
    weight = np.ones(stop-start)
    weight[[0,-1]] = .5
    result[start:stop] = word[start:stop]*(1-weight[:,None])+frames*weight[:,None]
    return result


def materials(library, excluded):
    lexicon = load(LEXICON)
    held = set(load(ROOT/"teacher-boundaries-1/donor-audit.json")["held"])
    lexicon = {word:seq for word,seq in lexicon.items() if word not in excluded}
    donors, _ = teacher_donors(library,lexicon,held)
    result = []
    for (voice,word),pcm in sorted(connected.samples(BANK/"connected-word-bank").items()):
        if voice in TEST_VOICES or word not in donors:
            continue
        clip = timing.trim_unit(pcm)
        tracks = gate_state(frame_features(clip))
        cuts = transferred_edges(donors[word],tracks)
        for phone,a,b in zip(lexicon[word],cuts[:-1],cuts[1:],strict=True):
            if phone in PHONES and b-a>=3:
                result.append(dict(voice=voice,word=word,phone=phone,span=(int(a),int(b)),
                                   samples=len(clip),tracks=tracks,gesture=resize(tracks[a:b])))
    return result


def run(plan,out,library):
    out.mkdir(parents=True,exist_ok=False)
    prompts = load(plan/"prompts.json")
    excluded = {r["word"] for r in prompts}|{r["alternate"] for r in prompts}
    data = materials(library,excluded)
    if not data or excluded & {row["word"] for row in data}:
        raise ValueError("Empty or overlapping repair training data")
    rng = np.random.default_rng(SEED)
    core = AcousticProduction()
    gestures = np.stack([r["gesture"] for r in data])
    center = gestures.mean(axis=0)
    scale = gestures.reshape(-1,gestures.shape[-1]).std(axis=0).clip(min=.12)
    identity = {phone:np.eye(len(PHONES),dtype=np.float32)[i] for i,phone in enumerate(PHONES)}
    states, sensed, desired, corrections = [], [], [], []
    observation, labels = [], []
    for i,target in enumerate(data):
        tracks,span,samples = target["tracks"],target["span"],target["samples"]
        measured = observe(core,tracks,span,samples,SEED+i)
        observation.append(measured)
        labels.append(identity[target["phone"]])
        donors = [other for other in data if other["phone"] != target["phone"] and other["voice"] == target["voice"]]
        for j in range(2):
            other = donors[int(rng.integers(len(donors)))]
            amount = rng.uniform(.65,1.)
            corrupt = gate_state((1-amount)*target["gesture"]+amount*other["gesture"])
            changed = replace(tracks,span,corrupt)
            actual = resize(changed[span[0]:span[1]])
            raw = observe(core,changed,span,samples,SEED+i*3+j)
            desired.append(identity[target["phone"]])
            states.append(((actual-center)/scale).ravel())
            sensed.append(raw)
            corrections.append(((target["gesture"]-actual)/scale).ravel())
            if amount>.82:
                observation.append(raw)
                labels.append(identity[other["phone"]])
    audio_x = np.asarray(observation)
    audio_y = np.asarray(labels)
    obs_mean,obs_scale=audio_x.mean(axis=0),audio_x.std(axis=0).clip(min=.1)
    mx.random.seed(SEED)
    observer=nn.Sequential(nn.Linear(audio_x.shape[-1],64),nn.GELU(),nn.Linear(64,len(PHONES)))
    auditory_loss=train(observer,(audio_x-obs_mean)/obs_scale,audio_y,1200,
                        transform=lambda logits:mx.softmax(logits,axis=-1))
    observer.save_weights(str(out/"observer.safetensors"))
    base=np.column_stack([desired,states])
    z=(np.asarray(sensed)-obs_mean)/obs_scale
    corrections=np.asarray(corrections)
    models={}
    losses={}
    for arm,inputs in (("context-listening",z),("context-state-only",np.zeros_like(z))):
        x=np.column_stack([base,inputs])
        mx.random.seed(SEED+1)
        network=nn.Sequential(nn.Linear(x.shape[-1],112),nn.GELU(),nn.Linear(112,80),
                              nn.GELU(),nn.Linear(80,corrections.shape[-1]))
        losses[arm]=train(network,x,corrections,1700)
        network.save_weights(str(out/f"{arm}.safetensors"))
        models[arm]=network
    save(out/"training.json",dict(native_target_segments=len(data),correction_examples=len(z),
         observer_examples=len(audio_x),losses=losses,observer_loss=auditory_loss,
         training_words=sorted({row["word"] for row in data}),excluded_contrast_words=sorted(excluded)))
    np.savez(out/"normalization.npz",center=center,scale=scale,obs_mean=obs_mean,obs_scale=obs_scale)
    render_plan(plan,out,out,ROOT/"phone-contrast-1")


def render_plan(plan,out,weights,baseline_dir):
    out.mkdir(parents=True,exist_ok=True)
    prompts=load(plan/"prompts.json")
    with np.load(weights/"normalization.npz") as stats:
        center,scale=stats["center"],stats["scale"]
        obs_mean,obs_scale=stats["obs_mean"],stats["obs_scale"]
    observer=nn.Sequential(nn.Linear(len(obs_mean),64),nn.GELU(),nn.Linear(64,len(PHONES)))
    observer.load_weights(str(weights/"observer.safetensors"))
    models={}
    size=len(PHONES)+center.size+len(obs_mean)
    for arm in ("context-listening","context-state-only"):
        network=nn.Sequential(nn.Linear(size,112),nn.GELU(),nn.Linear(112,80),nn.GELU(),nn.Linear(80,center.size))
        network.load_weights(str(weights/f"{arm}.safetensors"))
        models[arm]=network
    identity={phone:np.eye(len(PHONES),dtype=np.float32)[i] for i,phone in enumerate(PHONES)}
    core=AcousticProduction()
    def probability(raw,phone):
        logits=infer(observer,raw[None,:])[0]
        probs=np.exp(logits-logits.max())
        return float(probs[PHONES.index(phone)]/probs.sum())

    engine=PhoneText(ROOT/"prospective-clock-1",load(plan/"extra-pronunciations.json"))
    baseline={row["uid"]:row for row in load(baseline_dir/"audio.json")}
    rows=[]
    for ordinal,row in enumerate(prompts):
        source=baseline[row["uid"]]
        paths={k:source["files"][k] for k in ("intended","planted")}
        intended_phone=engine.lexicon[row["word"]][row["changed_phone"]]
        traces={}
        if intended_phone in PHONES:
            intervals=source["intervals"]
            spec=dict(row,text=row["alternate_text"],intervals=intervals,samples=intervals[-1][-1])
            low,high=engine.acoustic_tracks(repair.tokenise(spec["text"]),row["voice_index"],"phone-targeted")
            cuts=prior_edges(engine.lexicon[row["alternate"]],engine.prior)
            a,b=cuts[row["changed_phone"]:row["changed_phone"]+2]
            span=int(a),int(b)
            word_count=intervals[-1][-1]-intervals[-1][0]
            seed=60421+ordinal
            for arm,model in models.items():
                original=low[-1]
                word=original.copy()
                listening=arm=="context-listening"
                raw=(observe(core,word,span,word_count,seed)-obs_mean)/obs_scale if listening else np.zeros_like(obs_mean)
                trace=[probability(raw,intended_phone)] if listening else []
                for _ in range(PASSES):
                    state=resize(word[a:b])
                    inputs=np.r_[identity[intended_phone],((state-center)/scale).ravel(),raw]
                    delta=infer(model,inputs[None,:])[0].reshape(state.shape)*scale
                    proposal=replace(original,span,gate_state(state+GAIN*delta))
                    if listening:
                        sensed=(observe(core,proposal,span,word_count,seed)-obs_mean)/obs_scale
                        if probability(sensed,intended_phone)>probability(raw,intended_phone):
                            word,raw=proposal,sensed
                        trace.append(probability(raw,intended_phone))
                    else:
                        word=proposal
                result=low.copy()
                result[-1]=word
                wave=synthesize(engine,spec,result,high,ordinal)
                path=out/f"{row['uid']}-{arm}.wav"
                repair.emit(path,wave)
                paths[arm]=str(path)
                traces[arm]=trace
        rows.append(dict(row,files=paths,intervals=source["intervals"],trace=traces))
    save(out/"audio.json",rows)
    save(out/"protocol.json",dict(expected_input="Phone identity, current controls and local audible word context",
        generations=len(rows),repair_cases=sum("context-listening" in row["files"] for row in rows),
        repair_passes=PASSES,upper_band_frozen=True,target_recording_access=False,
        independent_evaluator_used_in_training=False,held_voices=TEST_VOICES,
        matching="Same source examples, architecture, optimization and update limit for masked and listening arms. "
                 "Only the listening arm observes the waveform and gates proposals.",
        training_labels="Clean and corrupted synthesized words derived from native aligned donor clips. "
                        "Strong swaps are labeled by the substituted phone for the local observer."))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--library",type=Path)
    parser.add_argument("--render-from",type=Path)
    parser.add_argument("--baseline",type=Path)
    args=parser.parse_args()
    if args.render_from is not None and args.baseline is not None:
        render_plan(args.plan,args.out,args.render_from,args.baseline)
    elif args.library is not None:
        run(args.plan,args.out,args.library)
    else:
        parser.error("Provide --library for training or --render-from and --baseline")
