"""Summarize independent lexical contrasts and observer tracking on generated VOT."""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from media_library.unified_speech_strategy import load,save


def grade_grapheme(render,out):
    from .repair_gate_audit import grapheme

    rows = load(render/"audio.json")
    for row in rows:
        row["alternate_text"] = f"We can say {row['alternate']}."
    records = grapheme(rows)
    out.mkdir(parents=True,exist_ok=False)
    save(out/"grades.json",[dict(uid=uid,arm=arm,margin=score)
                            for (uid,arm),score in records.items()])
    report = {}
    for arm in rows[0]["files"]:
        scores = [score for (_,key),score in records.items() if key==arm]
        report[arm] = dict(p_favored=sum(score>0 for score in scores),cases=len(scores),
                           median_p_margin=float(np.median(scores)))
    save(out/"scores.json",report)
    print(report,flush=True)


def run(render,judges,out):
    grades = {(record["uid"],record["arm"]):record["margin"] for record in load(judges/"grades.json")}
    rows = load(render/"measurements.json")
    contrasts = []
    by_word = {}
    for row in rows:
        uid = row["uid"]
        distance = {arm:abs(row[arm]["vot_ms"]-row["target_ms"])
                    for arm in ("base","burst_only","open_vot","feedback_vot")}
        margins = {arm:grades[uid,arm] for arm in (*distance,"b_target")}
        word = by_word.setdefault(row["word"], Counter())
        word["cases"] += 1
        for arm in margins:
            word[arm] += margins[arm]>0
        contrasts.append(dict(uid=uid,word=row["word"],distance=distance,margins=margins,
                              changed=len(row["trials"])>1 and row["open_vot"]!=row["feedback_vot"]))
    summary = {}
    for before,after in (("base","burst_only"),("base","open_vot"),("open_vot","feedback_vot"),("base","feedback_vot")):
        shifted = [r for r in contrasts if r["distance"][after]<r["distance"][before]-1e-7]
        delta = np.array([r["margins"][after]-r["margins"][before] for r in contrasts])
        summary[f"{before}_to_{after}"] = dict(observer_improved=len(shifted),ctc_margin_improved=int((delta>1e-6).sum()),
             ctc_margin_worsened=int((delta< -1e-6).sum()),
             ctc_margin_improved_when_observer_improved=sum(r["margins"][after]>r["margins"][before]+1e-6 for r in shifted),
             median_ctc_margin_change=float(np.median(delta)),
             ctc_rescues=sum(r["margins"][before]<=0<r["margins"][after] for r in contrasts),
             ctc_regressions=sum(r["margins"][before]>0>=r["margins"][after] for r in contrasts))
    out.mkdir(parents=True,exist_ok=False)
    save(out/"scores.json",dict(cases=len(contrasts),changed_by_feedback=sum(r["changed"] for r in contrasts),
                              intended_p_recognized_by_word=by_word,paired_changes=summary,
                              b_control="The same likelihood margin is positive for /p/. Lower /p/ counts are better "
                                        "when the renderer received the /b/ word."))
    save(out/"measurements.json",contrasts)
    print(summary,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("render",type=Path)
    parser.add_argument("judges",type=Path)
    parser.add_argument("out",type=Path,nargs="?")
    parser.add_argument("--grade-grapheme",action="store_true")
    args=parser.parse_args()
    if args.grade_grapheme:
        grade_grapheme(args.render,args.judges)
    elif args.out:
        run(args.render,args.judges,args.out)
    else:
        parser.error("Provide an audit output path, or run --grade-grapheme")
