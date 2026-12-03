"""Evaluate reference-free timing without aligning it to the teacher for inference."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_fresh_benchmark as fresh
from media_library.unified_say_diagnostic_asr import recognize_ctc,summarize
from media_library.unified_speech_strategy import audio,load,save


def run(root):
    rows=load(root/"audio.json")
    try:
        fresh.whisper_grades(rows,root/"whisper-free.json","small.pt","mps")
    except RuntimeError:
        fresh.whisper_grades(rows,root/"whisper-free.json","small.pt","cpu")
    ctc=recognize_ctc(rows)
    save(root/"ctc-utterances.json",ctc)
    duration=[len(audio(row["files"]["free"]))/len(audio(row["reference_audio_for_scoring_only"])) for row in rows]
    totals=dict(whisper=summarize({"all":load(root/"whisper-free.json")}),ctc=summarize({"all":ctc}),
                duration_ratio={"median":float(np.median(duration)),
                                "mean_absolute_departure":float(np.mean(abs(np.array(duration)-1)))})
    save(root/"scores.json",totals)
    print({k:(v["all"]["free"]["errors"],v["all"]["free"]["words"]) for k,v in totals.items() if "all" in v},flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    run(p.parse_args().root)
