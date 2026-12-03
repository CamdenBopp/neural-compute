"""Check whether a stop-cue selector improves independent recognition."""
import argparse
from pathlib import Path

import numpy as np

from media_library.unified_speech_strategy import audio
from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE, emit


def grade_grapheme(render,out):
    from .repair_gate_audit import grapheme

    output = grapheme(load(render/"audio.json"))
    out.mkdir(parents=True,exist_ok=False)
    save(out/"grades.json",[dict(uid=uid,arm=arm,margin=margin) for (uid,arm),margin in output.items()])


def run(render,first,second,out):
    raw = load(render/"measurements.json")
    results = []
    systems = ("base","timing","multiple","grapheme_best","phonetic_best")
    judges = {name:{(row["uid"],row["arm"]):row["margin"] for row in load(path/"grades.json")}
              for name,path in (("phonetic",first),("grapheme",second))}
    for row in raw:
        uid = row["uid"]
        candidates = {arm:{name:values[uid,arm] for name,values in judges.items()} for arm in row["candidates"]}
        choices = dict(base="base",**row["selections"])
        choices.update({f"{name}_best":max(candidates,key=lambda arm:candidates[arm][name]) for name in judges})
        selected = {system:candidates[arm] for system,arm in choices.items()}
        results.append(dict(uid=uid,phone=row["phone"],word=row["word"],choices=choices,
                            metrics=selected,candidate_margins=candidates))
    summary = {}
    for name in judges:
        summary[name] = {}
        for system in systems:
            values = [r["metrics"][system][name] for r in results]
            initial = [r["metrics"]["base"][name] for r in results]
            summary[name][system] = dict(correct=sum(m>0 for m in values),
                correct_by_phone={phone:sum(r["metrics"][system][name]>0 for r in results if r["phone"]==phone)
                                  for phone in ("p","b")},
                median_margin=float(np.median(values)),
                rescues=sum(a<=0<b for a,b in zip(initial,values,strict=True)),
                regressions=sum(a>0>=b for a,b in zip(initial,values,strict=True)),
                switches=sum(r["choices"][system]!="base" for r in results))
    out.mkdir(parents=True,exist_ok=False)
    save(out/"measurements.json",results)
    save(out/"scores.json",dict(cases=len(results),judge_results=summary,
        note="Recognizer-best rows are hindsight bounds and are not deployed selectors. "
             "Each target uses the same candidate audio for all selection policies."))
    audible = [r for r in results if r["choices"]["multiple"]!=r["choices"]["timing"]]
    if audible:
        # A fixed manifest order chooses the example without looking at a recognition score.
        example = audible[0]
        ordered = ("base","timing","multiple")
        source = next(r for r in load(render/"audio.json") if r["uid"]==example["uid"])
        pause = np.zeros(round(.35*RATE))
        parts = [part for system in ordered
                 for part in (audio(source["files"][example["choices"][system]]),pause)]
        emit(out/"listen-base-timing-multiple.wav",np.concatenate(parts))
        save(out/"listening.json",dict(uid=source["uid"],text=source["text"],order=list(ordered),
                                      choices={key:example["choices"][key] for key in ordered}))
    print(summary,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("render",type=Path)
    parser.add_argument("paths",type=Path,nargs="+")
    parser.add_argument("--grade-grapheme",action="store_true")
    args = parser.parse_args()
    if args.grade_grapheme and len(args.paths)==1:
        grade_grapheme(args.render,args.paths[0])
    elif not args.grade_grapheme and len(args.paths)==3:
        run(args.render,*args.paths)
    else:
        parser.error("Provide GRAPHEME_OUT with --grade-grapheme, or PHONE GRAPHEME OUT for the joint audit")
