"""Score the learned and recorded conditions with the same waveform and ASR verifiers."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_fresh_benchmark as fresh
from media_library import unified_speech_seam_verifier as seam
from media_library.unified_say_diagnostic_asr import recognize_ctc, summarize
from media_library.unified_speech_strategy import audio,load,save

BANK=Path("artifacts/unified-model/word-clarity-1")


def run(folder):
    rows=load(folder/"audio.json")
    old={(r["uid"],r["arm"]):r for r in load(BANK/"fresh-50/heldback-whisper-small.json")}
    detached=[]
    frozen=Path("artifacts/resonance/matched-word-1")
    cached={}
    archives = (frozen, frozen.parent/"split-excitation-1", frozen.parent/"control-capacity-1",
                frozen.parent/"noise-recurrence-2")
    for archive in archives:
        if folder.resolve()==archive.resolve() or not (archive/"whisper-all.json").is_file():
            continue
        cases={r["uid"]:r["files"] for r in load(archive/"audio.json")}
        cached.update({(r["uid"],r["arm"],cases[r["uid"]][r["arm"]]):r
                       for r in load(archive/"whisper-all.json") if r["arm"] not in ("recorded","say")})
    selection=BANK/"fresh-50/selected-audio.json"
    if selection.is_file():
        for row in load(selection):
            uid=row["uid"]
            cached[uid,"recorded-automatic",row["files"]["automatic"]]=dict(
                old[uid,"automatic"],arm="recorded-automatic")
    replay=[]
    for row in rows:
        new={}
        for arm,file in row["files"].items():
            if arm in ("recorded","say"):
                continue
            key=row["uid"],arm,file
            if key in cached:
                replay.append(cached[key])
            else:
                new[arm]=file
        detached.append(dict(row,files=new))
    try:
        fresh.whisper_grades(detached,folder/"whisper-neural.json","small.pt","mps")
    except RuntimeError:
        fresh.whisper_grades(detached,folder/"whisper-neural.json","small.pt","cpu")
    grades=load(folder/"whisper-neural.json")+replay
    for row in rows:
        uid=row["uid"]
        grades.extend([dict(old[uid,"connected"],arm="recorded"),old[uid,"say"]])
    ctc=recognize_ctc(rows)
    save(folder/"whisper-all.json",grades)
    save(folder/"ctc-all.json",ctc)
    ref_scores={}
    scales=load(BANK/"seam-verifier.json")["scales"]
    for row in rows:
        reference=audio(row["files"]["say"])
        ref_profile=seam.acoustic_profile(reference)
        for arm,file in row["files"].items():
            candidate=audio(file)
            score=seam.verdict(seam.features(seam.boundary_measurements(
                reference,candidate,row["intervals"],reference_profile=ref_profile)),scales)
            ref_scores[row["uid"],arm]=score
    joined={}
    for row in grades:
        summary=joined.setdefault(row["arm"],[])
        summary.append(ref_scores[row["uid"],row["arm"]])
    results=dict(whisper=summarize({"all":grades}),ctc=summarize({"all":ctc}),
                continuity={k:dict(passed=sum(x["passes"] for x in v),
                                   score=float(np.median([x["score"] for x in v]))) for k,v in joined.items()})
    save(folder/"scores.json",results)
    print({key:{name:(row["errors"],row["words"]) for name,row in collection["all"].items()}
           for key,collection in results.items() if key in ("ctc","whisper")},flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    run(p.parse_args().folder)
