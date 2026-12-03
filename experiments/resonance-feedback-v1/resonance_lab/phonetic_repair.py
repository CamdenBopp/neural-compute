"""Use a local listening verifier to repair generated word spans without recorded speech."""
import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read

from media_library import unified_speech_fresh_benchmark as fresh
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import load, save

BASE = Path("artifacts/resonance")
ROUTER = "base.en.pt"
ARMS = ("phone-highband", "targeted-contexts-fixed-upper", "matched-control-fixed-upper",
        "single-neighbor-fixed-upper")
ROUNDS = 2


def grade(rows, path):
    try:
        fresh.whisper_grades(rows,path,ROUTER,"mps")
    except RuntimeError:
        fresh.whisper_grades(rows,path,ROUTER,"cpu")
    return {(r["uid"],r["arm"]):r for r in load(path)}


def misses(grade):
    return {edit[0] for key in ("substitutions","deletions") for edit in grade[key]}


def patch(base, donor, span):
    rate, first = read(base)
    other_rate, second = read(donor)
    if rate!=repair.RATE or other_rate!=rate or first.shape!=second.shape or first.ndim!=1:
        raise ValueError("Repair candidates must share the same mono timing and sample rate")
    a,b = span
    fade = min(round(.006*rate),(b-a)//3)
    if fade<1:
        raise ValueError("Repair interval is too short")
    gain = np.ones(b-a)
    ramp = .5-.5*np.cos(np.linspace(0,np.pi,fade))
    gain[:fade],gain[-fade:] = ramp,ramp[::-1]
    result = first.copy()
    result[a:b] = np.rint(first[a:b]*(1-gain) + second[a:b]*gain).astype(first.dtype)
    return result


def run(out):
    from scipy.io.wavfile import write

    out.mkdir(parents=True,exist_ok=False)
    training = load(BASE/"context-training-1/audio.json")
    context = {r["uid"]:r["files"] for r in load(BASE/"phone-context-1/audio.json")}
    candidates = []
    for row in training:
        files = {name:(row["files"][name] if name in row["files"] else context[row["uid"]][name])
                 for name in ARMS}
        candidates.append(dict(row,files=files))
    static = grade(candidates,out/"router-full.json")
    decisions = {}
    for row in candidates:
        uid = row["uid"]
        best = min(ARMS,key=lambda arm:static[uid,arm]["errors"])
        decisions[uid] = dict(whole_sentence=best, patch_file=row["files"][ARMS[0]],
                              patch_score=static[uid,ARMS[0]], attempted=[],trials=[])
    for cycle in range(ROUNDS):
        batches = []
        for row in candidates:
            uid = row["uid"]
            state = decisions[uid]
            errors = sorted(misses(state["patch_score"])-set(state["attempted"]))
            if not errors:
                continue
            votes = {word:sum(word not in misses(static[uid,arm]) for arm in ARMS) for word in errors}
            index = max(errors,key=lambda word:votes[word])
            if votes[index]==0:
                continue
            state["attempted"].append(index)
            paths = {}
            for arm in ARMS:
                file = out/f"{uid}-pass{cycle+1}-{arm}.wav"
                write(file,repair.RATE,patch(state["patch_file"],row["files"][arm],row["intervals"][index]))
                paths[arm] = str(file)
            batches.append(dict(row,files=paths))
        grades = grade(batches,out/f"router-pass{cycle+1}.json") if batches else {}
        for row in batches:
            uid = row["uid"]
            state = decisions[uid]
            index = state["attempted"][-1]
            prior = state["patch_score"]
            acceptable = [arm for arm in ARMS if grades[uid,arm]["errors"] < prior["errors"]
                          and index not in misses(grades[uid,arm])
                          and misses(grades[uid,arm]) <= misses(prior)]
            selected = min(acceptable,key=lambda arm:grades[uid,arm]["errors"]) if acceptable else None
            state["trials"].append(dict(pass_number=cycle+1,index=index,selected=selected,
                                       router_errors={arm:grades[uid,arm]["errors"] for arm in ARMS}))
            if selected:
                state["patch_file"] = row["files"][selected]
                state["patch_score"] = grades[uid,selected]
    output = []
    for original,row in zip(training,candidates,strict=True):
        uid = row["uid"]
        state = decisions[uid]
        paths = {name:original["files"][name] for name in ("recorded","say",*ARMS[:-1])}
        paths["single-neighbor-fixed-upper"] = row["files"]["single-neighbor-fixed-upper"]
        paths["whole-sentence-route"] = row["files"][state["whole_sentence"]]
        paths["local-listening-repair"] = state["patch_file"]
        output.append(dict(row,files=paths))
    save(out/"audio.json",output)
    save(out/"decisions.json",decisions)
    scope = load(BASE/"context-training-1/protocol.json")
    save(out/"protocol.json",dict(router=ROUTER,held_word_types=scope["held_word_types"],
         heldback=["Whisper small","wav2vec2"],candidates=ARMS,maximum_patch_passes=ROUNDS,
         routing_objective="Whole sentence chooses minimum base.en word edits. Local repair starts from the original "
                           "phone-highband arm, and accepts a patch only if base.en confirms the target word, "
                           "sees strictly fewer edits, and records no newly wrong reference word position.",
         timing="Same pre-existing word intervals. Every splice uses 6 ms internal fades and leaves surrounding PCM identical.",
         query_accounting="Up to four full sentence candidates plus four patch candidates per triggered pass. "
                          "The two held-back recognizers contribute no routing information.",
         use_of_held_word_labels="Used for reporting only, never for candidate choice.",no_recorded_word_replay=True))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    run(parser.parse_args().out)
