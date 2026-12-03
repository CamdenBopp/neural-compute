"""Compare timing conditions while grading only their frozen rendered speech."""
import argparse
from pathlib import Path

import numpy as np

from media_library.unified_say_diagnostic_asr import tokens
from media_library.unified_speech_strategy import load,save

from .speech_feedback_scores import run as speech_scores


def run(out,plan,clock,free,timed):
    out.mkdir(parents=True,exist_ok=False)
    raw=load(free/"audio.json")
    aligned={row["uid"]:row for row in load(timed/"audio.json")}
    novel=set(load(plan/"extra-pronunciations.json"))
    held=set(load(clock/"protocol.json")["excluded_words"])
    rows=[]
    ratio=[]
    for row in raw:
        control=aligned[row["uid"]]
        if (row["text"],row["voice"],row["group"])!=(control["text"],control["voice"],control["group"]):
            raise ValueError("Free timing and reference timing use different cases")
        paths=row["files"]|control["files"]|{"reference":control["reference"]}
        rows.append(dict(row,files=paths))
        ratio.append(row["intervals"][-1][-1]/control["samples"])
    save(out/"audio.json",rows)
    speech_scores(out)
    audit={"word_groups":{"withheld_original":sorted(held),"registered_new":sorted(novel)},
           "duration_ratio":{"median":float(np.median(ratio)),"ratios":ratio}}
    for judge,file in (("whisper","whisper.json"),("ctc","ctc-utterances.json")):
        result={}
        for row in load(out/file):
            arm=result.setdefault(row["arm"],{kind:dict(occurrences=0,substitutions=0,deletions=0)
                                              for kind in ("known","withheld_original","registered_new")})
            def group(word):
                if word in held:
                    return "withheld_original"
                return "registered_new" if word in novel else "known"
            for word in tokens(row["text"]):
                arm[group(word)]["occurrences"]+=1
            for kind in ("substitutions","deletions"):
                for hit in row[kind]:
                    arm[group(hit[1])][kind]+=1
        audit[judge]=result
    save(out/"word-groups.json",audit)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--plan",type=Path,required=True)
    parser.add_argument("--clock",type=Path,required=True)
    parser.add_argument("--free",type=Path,required=True)
    parser.add_argument("--timed",type=Path,required=True)
    args=parser.parse_args()
    run(args.out,args.plan,args.clock,args.free,args.timed)
