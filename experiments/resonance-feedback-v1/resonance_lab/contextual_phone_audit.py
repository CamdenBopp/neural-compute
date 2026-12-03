"""Compare local observer improvement with held-back phonetic judgments."""
import argparse
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from media_library.unified_speech_strategy import load,save


def run(renders,scores):
    protocol=load(renders/"protocol.json")
    held=set(protocol["held_voices"])
    traces={r["uid"]:r for r in load(renders/"audio.json") if "context-listening" in r["files"]}
    grades={(r["uid"],r["arm"]):r for r in load(scores/"grades.json")}
    summary={}
    for key,voices in (("all",None),("held_control_voices",held)):
        uids=[uid for uid,row in traces.items() if voices is None or row["voice_index"] in voices]
        original=[grades[uid,"planted"] for uid in uids]
        baseline=[traces[uid]["trace"]["context-listening"][0] for uid in uids]
        final=[traces[uid]["trace"]["context-listening"][-1] for uid in uids]
        metric=[row["margin"] for row in original]
        stat=spearmanr(baseline,metric).statistic if min(len(set(baseline)),len(set(metric)))>1 else None
        arms={}
        for arm in ("planted","context-listening","context-state-only","intended","native"):
            rows=[grades[uid,arm] for uid in uids]
            arms[arm]=dict(correct=sum(row["correct"] for row in rows),
                           median_margin=float(np.median([row["margin"] for row in rows])))
        summary[key]=dict(cases=len(uids),arms=arms,initial_observer_score_spearman=stat,
            local_improved=sum(a<b for a,b in zip(baseline,final,strict=True)),
            independent_margin_improved=sum(grades[uid,"planted"]["margin"]<grades[uid,"context-listening"]["margin"]
                                            for uid in uids))
    save(scores/"observer-audit.json",summary)
    print(summary,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("renders",type=Path)
    parser.add_argument("scores",type=Path)
    args=parser.parse_args()
    run(args.renders,args.scores)
