"""Break down the acoustic join score into its component measurements."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_seam_verifier as seam
from media_library.unified_speech_strategy import audio,load,save

ARMS=("phone-highband","local-join","context-join")


def run(out):
    rows=load(out/"audio.json")
    results=[]
    for row in rows:
        reference=audio(row["files"]["say"])
        source=seam.acoustic_profile(reference)
        for arm in ARMS:
            generated=audio(row["files"][arm])
            events=seam.boundary_measurements(reference,generated,row["intervals"],reference_profile=source)
            results.append(dict(uid=row["uid"],arm=arm,features=seam.features(events)))
    summary={}
    for arm in ARMS:
        subset=[r["features"] for r in results if r["arm"]==arm]
        summary[arm]={}
        for key in subset[0]:
            values=[r[key] for r in subset if r[key] is not None]
            summary[arm][key]=dict(cases=len(values),median=float(np.median(values)) if values else None)
    save(out/"join-component-audit.json",dict(summary=summary,per_sentence=results))
    print(summary,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    run(parser.parse_args().out)
