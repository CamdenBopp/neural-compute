"""Learn a punctuation-conditioned phrase-ending pitch change from paired readings."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import audio,load,save

from .phone_contrast import synthesize
from .phone_text import PhoneText
from .word_production import TIMES,frame_features

ROOT=Path("artifacts/resonance")
POINTS=16


def voice_features(voice,voices):
    return np.r_[1.,np.eye(len(voices))[voices.index(voice)]]


def profile(row):
    wave=audio(row["reference"])
    end_words=np.asarray(row["intervals"][-2:])
    coordinates=np.concatenate([np.linspace(a,b-1,POINTS) for a,b in end_words])/max(len(wave)-1,1)
    controls=frame_features(wave,coordinates)
    return controls[:,-2],controls[:,-1]>.56


def fit(plan,out):
    out.mkdir(parents=True,exist_ok=False)
    rows=[r for r in load(plan/"references.json") if r["split"]=="train"]
    pairs={(row["family"],row["voice_index"],row["mode"]):row for row in rows}
    paired=sorted({(row["family"],row["voice_index"]) for row in rows})
    voices=sorted({r["voice_index"] for r in rows})
    x,y,mask=[],[],[]
    for family,voice in paired:
        first,valid_first=profile(pairs[family,voice,"statement"])
        second,valid_second=profile(pairs[family,voice,"question"])
        x.append(voice_features(voice,voices))
        y.append(second-first)
        mask.append(valid_first&valid_second)
    x,y,mask=np.asarray(x),np.asarray(y),np.asarray(mask)
    strength=np.eye(x.shape[1])*3
    strength[0,0]=.2
    weights=[]
    for i in range(mask.shape[1]):
        usable=mask[:,i]
        matrix=x[usable]
        target=y[usable,i]
        weights.append(np.linalg.solve(matrix.T@matrix+strength,matrix.T@target))
    ramp=np.r_[np.zeros(POINTS),np.linspace(0,1,POINTS)]
    ramp_weights=[]
    for voice in voices:
        selected=np.asarray([v==voice for _,v in paired])[:,None]*mask
        ramp_weights.append(float(np.sum(selected*ramp*y)/(1e-6+np.sum(selected*ramp**2))))
    np.savez(out/"pitch-contour.npz",weights=np.asarray(weights).T,voices=voices,ramp_weights=ramp_weights)
    save(out/"training.json",dict(train_pairs=len(paired),train_families=len({i for i,_ in paired}),
         per_bin_voiced_pairs=mask.sum(axis=0).tolist(),bins_per_word=POINTS,
         target="Paired log-F0 difference on the final two words. Fit each bin only when both teacher readings are voiced.",
         ramp_calibration_st=[float(a*12/np.log(2)) for a in ramp_weights],
         voice_ids=voices,training_used_held_recordings=False))


def run(plan,weights,out):
    out.mkdir(parents=True,exist_ok=False)
    rows=[r for r in load(plan/"prompts.json") if r["split"]=="test"]
    engine=PhoneText(ROOT/"prospective-clock-1",{})
    with np.load(weights/"pitch-contour.npz") as checkpoint:
        coefficients=checkpoint["weights"]
        voices=checkpoint["voices"].tolist()
        ramp_weights=checkpoint["ramp_weights"]
    by_pair={(row["family"],row["voice_index"],row["mode"]):row for row in rows}
    result=[]
    for ordinal,(family,voice) in enumerate(sorted({(r["family"],r["voice_index"]) for r in rows})):
        statement=by_pair[family,voice,"statement"]
        question=by_pair[family,voice,"question"]
        natural,intervals=engine.render(statement,ordinal,"phone-targeted")
        spec=dict(question,intervals=intervals,samples=len(natural))
        words=repair.tokenise(statement["text"])
        low,high=engine.acoustic_tracks(words,voice,"phone-targeted")
        predicted=(voice_features(voice,voices)@coefficients).reshape(2,POINTS)
        learned=low.copy()
        for index in range(2):
            correction=np.interp(TIMES,np.linspace(0,1,POINTS),predicted[index])
            learned[-2+index,:,-2]+=np.clip(correction,-.45,.45)
        fixed=low.copy()
        fixed[-1,:,-2]+=TIMES*(4*np.log(2)/12)
        calibrated=low.copy()
        calibrated[-1,:,-2]+=np.clip(TIMES*ramp_weights[voices.index(voice)],-.45,.45)
        waves={"generated-statement":natural,"generated-unconditioned-question":natural,
               "generated-fixed-rise":synthesize(engine,spec,fixed,high,ordinal),
               "generated-calibrated-rise":synthesize(engine,spec,calibrated,high,ordinal),
               "generated-learned-question":synthesize(engine,spec,learned,high,ordinal)}
        files={}
        for arm,wave in waves.items():
            path=out/f"{family:02d}-{voice:03d}-{arm}.wav"
            repair.emit(path,wave)
            files[arm]=str(path)
        result.append(dict(uid=f"{family:02d}-{voice:03d}",family=family,voice=statement["voice"],
                          voice_index=voice,text=statement["text"],intervals=intervals,files=files,
                          learned_log_pitch_offset=predicted.tolist()))
    save(out/"audio.json",result)
    save(out/"protocol.json",dict(held_pairs=len(result),identical_lexical_content=True,identical_word_timing=True,
         frozen="Only the log-pitch control of the final two words changes. All phone, duration and noise controls are held fixed.",
         zero_control="Unconditioned question and statement render the same PCM.",
         fixed_control="A four-semitone linear ramp over the last word.",
         calibrated_control="Fit one final-word rising ramp to each voice using the same voiced training bins, without held data.",
         learned_control="Ridge estimate of the reference question-minus-statement contour.",
         reference_waveforms_used_during_generation=False,runtime_tts_calls=0))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--weights",type=Path)
    args=parser.parse_args()
    fit(args.plan,args.out) if args.weights is None else run(args.plan,args.weights,args.out)
