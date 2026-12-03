"""Audit timed and energy-matched diffuse releases with two contrast judges."""
import argparse
from pathlib import Path

import numpy as np

from media_library.unified_speech_strategy import load,save
from .repair_gate_audit import grapheme


def run(plan,renders,phonetic,out,reuse=None,old_renders=None):
    out.mkdir(parents=True,exist_ok=False)
    rows=[r for r in load(renders/"audio.json") if r["release_receipts"]]
    native={r["uid"]:r["files"]["native"] for r in load(plan/"native-audio.json")}
    scores={(r["uid"],r["arm"]):r["margin"] for r in load(phonetic/"grades.json")}
    for row in rows:
        row["files"]["native"]=native[row["uid"]]
    orthographic={}
    if reuse is not None:
        previous={r["uid"]:r["files"] for r in load(old_renders/"audio.json")}
        saved={(r["uid"],r["arm"]):r["grapheme"] for r in load(reuse/"grades.json")}
        unresolved=[]
        for row in rows:
            uid=row["uid"]
            remaining={}
            for arm,file in row["files"].items():
                prior=native[uid] if arm=="native" else previous[uid].get(arm)
                if (uid,arm) in saved and prior==file:
                    orthographic[uid,arm]=saved[uid,arm]
                else:
                    remaining[arm]=file
            if remaining:
                unresolved.append(dict(row,files=remaining))
        orthographic.update(grapheme(unresolved))
    else:
        orthographic=grapheme(rows)
    summary={}
    for judge,data in (("phonetic_ctc",scores),("grapheme_ctc",orthographic)):
        results={}
        for arm in rows[0]["files"]:
            values=[data[r["uid"],arm] for r in rows]
            results[arm]=dict(correct=sum(v>0 for v in values),cases=len(values),median_margin=float(np.median(values)))
            if arm.startswith(("intended-","planted-")):
                base=arm.split("-",1)[0]
                preceding=[data[r["uid"],base] for r in rows]
                results[arm].update(recovered=sum(a<=0<b for a,b in zip(preceding,values,strict=True)),
                                    newly_wrong=sum(a>0>=b for a,b in zip(preceding,values,strict=True)))
        summary[judge]=results
    raw=[dict(uid=r["uid"],arm=arm,phonetic=scores[r["uid"],arm],grapheme=orthographic[r["uid"],arm])
         for r in rows for arm in r["files"]]
    save(out/"scores.json",summary)
    save(out/"grades.json",raw)
    print(summary,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("renders",type=Path)
    parser.add_argument("phonetic",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--reuse",type=Path)
    parser.add_argument("--old-renders",type=Path)
    args=parser.parse_args()
    if (args.reuse is None)!=(args.old_renders is None):
        parser.error("Provide both prior grades and their render paths")
    run(args.plan,args.renders,args.phonetic,args.out,args.reuse,args.old_renders)
