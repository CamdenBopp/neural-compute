"""Score the learned and recorded conditions with the same waveform and ASR verifiers."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_fresh_benchmark as fresh
from media_library import unified_speech_seam_verifier as seam
from media_library.unified_say_diagnostic_asr import recognize_ctc, summarize, tokens
from media_library.unified_speech_strategy import audio,load,save

BANK=Path("artifacts/unified-model/word-clarity-1")


def audit_held_words(folder, grades, ctc):
    protocol = folder/"protocol.json"
    if not protocol.is_file():
        return
    fields = load(protocol)
    held = set(fields.get("held_word_types", fields.get("held", [])))
    if not held:
        return
    report = {"withheld_types":sorted(held), "by_word":{}}
    for name, rows in (("whisper",grades),("ctc",ctc)):
        summary = {}
        by_word = {}
        for row in rows:
            arm = summary.setdefault(row["arm"], dict(held_occurrences=0, held_substitutions=0,
                                     held_deletions=0, other_occurrences=0, other_substitutions=0,
                                     other_deletions=0, unattributed_insertions=0))
            words = by_word.setdefault(row["arm"], {w:dict(occurrences=0,substitutions=0,deletions=0)
                                                    for w in sorted(held)})
            for word in tokens(row["text"]):
                arm["held_occurrences" if word in held else "other_occurrences"] += 1
                if word in held:
                    words[word]["occurrences"] += 1
            for kind in ("substitutions", "deletions"):
                for hit in row[kind]:
                    group = "held" if hit[1] in held else "other"
                    arm[f"{group}_{kind}"] += 1
                    if group == "held":
                        words[hit[1]][kind] += 1
            arm["unattributed_insertions"] += len(row["insertions"])
        report[name] = summary
        report["by_word"][name] = by_word
    save(folder/"held-word-audit.json", report)


def run(folder):
    rows=load(folder/"audio.json")
    old={(r["uid"],r["arm"]):r for r in load(BANK/"fresh-50/heldback-whisper-small.json")}
    detached=[]
    frozen=Path("artifacts/resonance/matched-word-1")
    cached={}
    archives = (frozen, frozen.parent/"split-excitation-1", frozen.parent/"control-capacity-1",
                frozen.parent/"noise-recurrence-2", frozen.parent/"teacher-boundaries-1",
                frozen.parent/"phoneme-highband-1", frozen.parent/"phone-context-1",
                frozen.parent/"context-training-1")
    aliases = {}
    for archive in archives:
        if folder.resolve()==archive.resolve() or not (archive/"whisper-all.json").is_file():
            continue
        cases={r["uid"]:r["files"] for r in load(archive/"audio.json")}
        cached.update({(r["uid"],r["arm"],cases[r["uid"]][r["arm"]]):r
                       for r in load(archive/"whisper-all.json") if r["arm"] not in ("recorded","say")})
    for (uid, arm, path), grade in cached.items():
        aliases[uid,path,grade["text"],grade["voice"]] = grade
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
            elif arm in ("whole-sentence-route","local-listening-repair") and (
                    alias := aliases.get((row["uid"],file,row["text"],row["voice"]))):
                replay.append(dict(alias,arm=arm))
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
    audit_held_words(folder, grades, ctc)
    print({key:{name:(row["errors"],row["words"]) for name,row in collection["all"].items()}
           for key,collection in results.items() if key in ("ctc","whisper")},flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    run(p.parse_args().folder)
