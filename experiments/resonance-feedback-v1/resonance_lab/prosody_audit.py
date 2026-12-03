"""Measure final pitch movement using an acoustic estimator independent of the fit."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_seam_verifier as seam
from media_library.unified_speech_strategy import audio,load,save


def ending(wave,intervals):
    _,(time,pitch)=seam.acoustic_profile(wave)
    (pstart,pstop),(start,stop)=intervals[-2:]
    previous=pitch[(time>=pstart)&(time<pstop)]
    final=pitch[(time>=start)&(time<stop)]
    previous=previous[np.isfinite(previous)]
    final=final[np.isfinite(final)]
    if len(previous)<3 or len(final)<3:
        return None
    tail=final[-max(2,len(final)//2):]
    return float(np.median(tail)-np.median(previous))


def run(plan,render,out,word_score_out=None):
    out.mkdir(parents=True,exist_ok=False)
    held={(r["family"],r["voice_index"],r["mode"]):r for r in load(plan/"references.json") if r["split"]=="test"}
    output=[]
    asr=[]
    for row in load(render/"audio.json"):
        key=(row["family"],row["voice_index"])
        reference={}
        for mode in ("statement","question"):
            native=held[key+(mode,)]
            reference[mode]=ending(audio(native["reference"]),native["intervals"])
        values={arm:ending(audio(file),row["intervals"]) for arm,file in row["files"].items()}
        output.append(dict(uid=row["uid"],text=row["text"],voice=row["voice"],native=reference,generated=values))
        asr.append(dict(row,group="prosody-held",files=row["files"]))
    usable=[r for r in output if None not in r["native"].values()]
    native_delta=[r["native"]["question"]-r["native"]["statement"] for r in usable]
    result={}
    for arm in ("generated-unconditioned-question","generated-fixed-rise","generated-calibrated-rise",
                "generated-learned-question"):
        deltas=[]
        target=[]
        for row in usable:
            initial,final=(row["generated"][k] for k in ("generated-statement",arm))
            if initial is not None and final is not None:
                deltas.append(final-initial)
                target.append(row["native"]["question"]-row["native"]["statement"])
        if not deltas:
            result[arm]=dict(valid_pairs=0)
            continue
        x=np.asarray(deltas)
        y=np.asarray(target)
        result[arm]=dict(valid_pairs=len(x),median_question_minus_statement_st=float(np.median(x)),
                         median_absolute_native_delta_error_st=float(np.median(abs(x-y))),
                         rising_cue=sum(float(v)>0 for v in x),
                         direction_agreement=sum(float(a)*float(b)>0 for a,b in zip(x,y,strict=True)))
    save(out/"measurements.json",output)
    save(out/"audio.json",asr)
    if word_score_out is not None:
        word_score_out.mkdir(parents=True,exist_ok=False)
        score_rows=[dict(row,files={arm:path for arm,path in row["files"].items()
                                   if arm!="generated-unconditioned-question"}) for row in asr]
        save(word_score_out/"audio.json",score_rows)
    save(out/"scores.json",dict(held_pairs=len(output),native_measurable=len(usable),
         native_rising_questions=sum(v>0 for v in native_delta),
         native_median_question_minus_statement_st=float(np.median(native_delta)) if native_delta else None,
         systems=result,
         method="Autocorrelation pitch track independent of the training fit. Compare the last half of reliably voiced "
                "frames in the final word to the voiced frames in the penultimate word. End movement is measured "
                "separately for statement and question. No perceptual naturalness ratings."))
    print(result,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("render",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--word-score-out",type=Path)
    args=parser.parse_args()
    run(args.plan,args.render,args.out,args.word_score_out)
