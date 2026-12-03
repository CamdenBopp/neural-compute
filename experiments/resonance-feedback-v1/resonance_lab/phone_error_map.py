"""Compare each repair trace with acoustic ranges learned on the native donor clips."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import load,save

from .phone_feedback import BANK,PHONES,POINTS,TEST_VOICES,corpus,features

CUES=("spectral_groups","spectral_change","log_level","log_pitch","voicing")


def as_array(raw):
    return {key:raw[:,part] for key,part in zip(CUES,(slice(0,4),slice(4,8),8,9,10),strict=True)}


def measured(step):
    return dict(spectral_groups=np.asarray(step["spectral_group_trace"]),
                spectral_change=np.asarray(step["spectral_change_trace"]),
                log_level=np.asarray(step["log_level_trace"]),
                log_pitch=np.log(step["pitch_estimate_hz"]),voicing=np.asarray(step["voicing_trace"]))


def run(out,lib):
    donor=corpus(lib,repair.units(BANK))
    donors=[row for row in donor if not row["held"] and row["voice"] not in TEST_VOICES]
    ranges={}
    for phone in PHONES:
        rows=np.stack([features(row["segment"]).reshape(POINTS,-1) for row in donors if row["phone"]==phone])
        lo=as_array(np.quantile(rows,.10,axis=0))
        hi=as_array(np.quantile(rows,.90,axis=0))
        ranges[phone]=dict(examples=len(rows),lower=lo,upper=hi)
    rows=[]
    for trial in load(out/"traces.json"):
        expected=trial["expected"]
        target=ranges[expected]
        deviations=[]
        for step in trial["steps"]:
            cues=measured(step)
            distance={}
            for key in CUES:
                # Pitch is meaningful only where the observed and target sounds are voiced.
                mask=(cues["voicing"]>.5)&(target["upper"]["voicing"]>.5) if key=="log_pitch" else None
                a,b=target["lower"][key],target["upper"][key]
                width=np.maximum(.08,b-a)
                difference=(np.maximum(a-cues[key],0)+np.maximum(cues[key]-b,0))/width
                valid=difference[mask] if mask is not None else difference
                distance[key]=float(valid.mean()) if valid.size else None
            deviations.append(distance)
        rows.append(dict(uid=trial["uid"],expected=expected,planted=trial["wrong"],steps=deviations))
    serialized={phone:dict(examples=values["examples"],
                           lower={k:v.tolist() for k,v in values["lower"].items()},
                           upper={k:v.tolist() for k,v in values["upper"].items()})
                for phone,values in ranges.items()}
    save(out/"acoustic-error-map.json",dict(training_ranges=serialized,rows=rows,
         measure="Distance outside the training phone's central 80% acoustic range, standardized by range width. "
                 "Broad spectral group and change tracks are acoustic proxies. The map does not measure physical formants or nasality."))
    print(len(rows),"closed-loop traces compared to native expectation ranges",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--library",type=Path,required=True)
    args=parser.parse_args()
    run(args.out,args.library)
