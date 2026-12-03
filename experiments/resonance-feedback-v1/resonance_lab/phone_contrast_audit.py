"""Audit paired consonant repairs on contrasts the native calibration can distinguish."""
import argparse
from pathlib import Path

from media_library.unified_speech_strategy import load,save


def run(folder):
    rows=load(folder/"grades.json")
    records={(r["uid"],r["arm"]):r for r in rows}
    native={(r["pair_id"],r["voice_index"]):[] for r in rows if r["arm"]=="native"}
    for row in rows:
        if row["arm"]=="native":
            native[row["pair_id"],row["voice_index"]].append(row)
    calibrated={key for key,pair in native.items() if len(pair)==2 and all(r["correct"] for r in pair)}
    report=dict(calibrated_pair_voice_cells=len(calibrated),total_pair_voice_cells=len(native),comparisons={})
    arms=("context-listening","context-state-only") if any(row["arm"]=="context-listening" for row in rows) else (
        "closed-loop","state-only")
    eligible=[row for row in rows if row["arm"]==arms[0]]
    for subset,details in (("all_repair_cases",eligible),("native_calibrated",[row for row in eligible
            if (row["pair_id"],row["voice_index"]) in calibrated])):
        choices={}
        for arm in arms:
            flips=[]
            for row in details:
                uid=row["uid"]
                initial=records[uid,"planted"]["correct"]
                final=records[uid,arm]["correct"]
                flips.append((initial,final))
            choices[arm]=dict(recovered=sum(not a and b for a,b in flips),
                              newly_wrong=sum(a and not b for a,b in flips),
                              stayed_wrong=sum(not a and not b for a,b in flips),
                              stayed_correct=sum(a and b for a,b in flips))
        report["comparisons"][subset]=dict(cases=len(details),by_arm=choices)
    save(folder/"audit.json",report)
    print(report,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    run(parser.parse_args().out)
