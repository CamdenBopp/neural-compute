"""Compare otherwise matched word planners trained with human and stock donors."""
import argparse
from pathlib import Path

import mlx.core as mx
import numpy as np
from scipy.signal import stft

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import load,save

from .boundary_training_plan import source_wave
from .context_training import examples
from .experiment import train
from .phone_text import PhoneText
from .phoneme_production import Controller,LEXICON,SEED,features
from .teacher_boundaries import teacher_donors,transferred_edges
from .word_production import BANK,frame_features

ROOT=Path("artifacts/resonance")
VOICE=5


def training_inputs(data,lexicon,donors,engine):
    row_map={row["uid"]:row["sides"] for row in load(data/"paired-source.json")}
    rows=load(data/"paired-index.json")
    contents={arm:[] for arm in ("human","stock")}
    for arm in contents:
        cache={}
        for row in rows:
            uid,word=row["uid"],row["word"]
            if word not in donors:
                raise ValueError(f"Unexpected donor word {word}")
            if uid not in cache:
                cache[uid]=source_wave(Path(row_map[uid][arm]["path"]))
            first,last=row["intervals"][arm]
            pcm=repair.normalized(cache[uid][first:last])
            target=frame_features(pcm)
            boundary=transferred_edges(donors[word],target)
            x=features(lexicon,engine.symbols,engine.voices,VOICE,("#",word,"#"),False,boundary)
            contents[arm].append((x,target))
    return contents


def spectrum_distance(target,candidate):
    # Align only by normalized duration and remove average level per frame.
    def describe(wave):
        _,_,z=stft(wave,fs=repair.RATE,nperseg=256,noverlap=192)
        amplitudes=np.maximum(abs(z[4:110]),1e-5)
        bands=np.stack([np.log(chunk.mean(axis=0)) for chunk in np.array_split(amplitudes,16)])
        bands-=bands.mean(axis=0)
        coordinate=np.linspace(0,1,bands.shape[1])
        return np.stack([np.interp(np.linspace(0,1,32),coordinate,band) for band in bands])
    return float(np.mean(abs(describe(target)-describe(candidate)))*20/np.log(10))


def run(out,data,lib):
    out.mkdir(parents=True,exist_ok=False)
    plan=ROOT/"prospective-plan-1"
    engine=PhoneText(ROOT/"prospective-clock-1",load(plan/"extra-pronunciations.json"))
    lexicon=load(LEXICON)
    audit=load(ROOT/"teacher-boundaries-1/donor-audit.json")
    held=set(audit["held"])
    donors,rejected=teacher_donors(lib,lexicon,held)
    if sorted(donors)!=audit["accepted"] or rejected!=audit["rejected"]:
        raise ValueError("The baseline phoneme donor set has changed")
    paired=training_inputs(data,lexicon,donors,engine)
    base_x,base_y=examples(connected.samples(BANK/"connected-word-bank"),lexicon,donors,engine.symbols,engine.voices)
    mean,scale=engine.low_center,engine.low_scale
    counts={}
    for arm in ("human","stock"):
        more_x,more_y=map(np.asarray,zip(*paired[arm]))
        x=np.concatenate([base_x,more_x])
        y=np.concatenate([base_y,more_y])
        mx.random.seed(SEED)
        model=Controller(x.shape[-1],False)
        loss=train(model,x,(y-mean)/scale,1600)
        tag=f"added-{arm}"
        model.save_weights(str(out/f"{tag}.safetensors"))
        engine.low[tag]=model
        counts[tag]=dict(added_words=len(more_x),loss=loss)
        print(tag,counts[tag],flush=True)
    if len({r["added_words"] for r in counts.values()})!=1:
        raise ValueError("The two data arms have different word budgets")
    audited=load(ROOT/"prospective-scores-1/audio.json")
    rows=[]
    for ordinal,row in enumerate(audited):
        files={k:row["files"][k] for k in ("phone-base-text","reference")}
        for arm in counts:
            wave,spans=engine.render(row,ordinal,arm)
            if spans!=[tuple(pair) for pair in row["intervals"]]:
                raise ValueError("The predicted word clock changed")
            path=out/f"{row['uid']}-{arm}.wav"
            repair.emit(path,wave)
            files[arm]=str(path)
        rows.append(dict(row,files=files))
    save(out/"audio.json",rows)
    save(out/"protocol.json",dict(base_recordings=len(base_x),pair_arms=counts,seed=SEED,updates=1600,
         held_word_types=sorted(held),one_donor_voice_code=VOICE,
         design="Added words match in transcript position; human and synthetic donors are each one reader. "
                "The same renderer voice code is used for both, so donor properties include speaker and recording domain.",
         frozen="Predicted timing, upper-band model, waveform renderer and baseline normalization.",
         runtime_tts_calls=0))
    evaluation=data/"native-evaluation.json"
    if evaluation.is_file():
        native=load(evaluation)
        metrics=[]
        waveform_cache={}
        sources={}
        for ordinal,row in enumerate(native):
            path=row["path"]
            if path not in waveform_cache:
                waveform_cache[path]=source_wave(Path(path))
            a,b=row["interval"]
            target=waveform_cache[path][a:b]
            for arm in ("phone-base",*counts):
                word=row["word"]
                if (word,arm) not in sources:
                    candidate,_=engine.render(dict(text=word,voice_index=VOICE),ordinal,arm)
                    sources[word,arm]=candidate
                metrics.append(dict(uid=row["uid"],word=word,cohort=row["cohort"],arm=arm,
                    log_spectral_distance_db=spectrum_distance(target,sources[word,arm])))
        save(out/"human-acoustic-grades.json",metrics)
        summary={}
        for cohort in sorted({r["cohort"] for r in metrics}):
            summary[cohort]={}
            for arm in ("phone-base",*counts):
                selected=[r["log_spectral_distance_db"] for r in metrics if (r["cohort"],r["arm"])==(cohort,arm)]
                summary[cohort][arm]=dict(segments=len(selected),median_log_spectral_distance_db=float(np.median(selected)))
        save(out/"human-acoustic-scores.json",summary)
        print(summary,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--paired",type=Path,required=True)
    parser.add_argument("--library",type=Path,required=True)
    args=parser.parse_args()
    run(args.out,args.paired,args.library)
