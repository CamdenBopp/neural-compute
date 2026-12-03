"""Calibrate generated-candidate selection and audit held words and voices."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

from media_library.unified_speech_strategy import load, save

ARMS = ("base","short","long","short_shaped","long_shaped")
POLICIES = ("base","timing","multiple","fixed_by_phone","ranker","guarded_ranker")
MIN_GAIN = .25


def feature(row,arm):
    candidates = row["candidates"]
    base = np.asarray(candidates["base"]["features"])
    candidate = np.asarray(candidates[arm]["features"])
    sign = 1 if row["phone"]=="p" else -1
    return np.r_[sign, sign*(candidate-base), base, [float(name==arm) for name in ARMS[1:]]]


def prepare(source, audit, out):
    raw = load(source/"measurements.json")
    manifest = load(source/"audio.json")
    assert {r["uid"] for r in raw}=={r["uid"] for r in manifest}
    manifest = {r["uid"]:r for r in manifest}
    grades = {r["uid"]:r["candidate_margins"] for r in load(audit/"measurements.json")}
    assert set(manifest)==set(grades)
    rows, frozen = [], []
    for row in raw:
        uid = row["uid"]
        meta = manifest[uid]
        others = [r for r in raw if manifest[r["uid"]]["pair_id"]!=meta["pair_id"]
                                  and manifest[r["uid"]]["voice_index"]!=meta["voice_index"]]
        def margin(r,a):
            return grades[r["uid"]][a]["grapheme"]

        inputs = np.asarray([feature(r,a) for r in others for a in ARMS[1:]])
        target = np.asarray([np.clip(margin(r,a)-margin(r,"base"),-3.,3.)
                             for r in others for a in ARMS[1:]])
        center = inputs.mean(axis=0)
        scale = inputs.std(axis=0).clip(1e-6)
        design = np.column_stack((np.ones(len(inputs)),(inputs-center)/scale))
        penalty = np.eye(design.shape[1])*18.
        penalty[0,0]=0.
        weights = np.linalg.solve(design.T@design+penalty,design.T@target)
        predictions = {"base":0.,**{
            a:float(np.r_[1.,(feature(row,a)-center)/scale]@weights) for a in ARMS[1:]}}
        best = max(ARMS,key=predictions.__getitem__)
        same_phone = [r for r in others if r["phone"]==row["phone"]]
        fixed = max(ARMS,key=lambda a:(sum(margin(r,a)>0 for r in same_phone),
                                       float(np.median([margin(r,a) for r in same_phone]))))
        selected = dict(base="base",**row["selections"],fixed_by_phone=fixed,
                        ranker=best,guarded_ranker=best if predictions[best]>MIN_GAIN else "base")
        frozen.append(dict(uid=uid,word=row["word"],alternate=meta["alternate"],phone=row["phone"],
                           voice_index=meta["voice_index"],pair_id=meta["pair_id"],
                           trained_on=[r["uid"] for r in others],selection=selected,predictions=predictions,
                           held_bank_source="generated-cue-candidate-bank"))
        rows.append(dict(uid=uid,text=meta["text"],voice=str(meta["voice_index"]),group="stop-contrast",
                         files=meta["files"]))
    out.mkdir(parents=True,exist_ok=False)
    save(out/"selections.json",frozen)
    save(out/"audio.json",rows)
    save(out/"protocol.json",dict(cases=len(frozen),candidates=len(frozen)*len(ARMS),
         feature_fit="Ridge regression predicts signed change in grapheme CTC margin from candidate cue "
                     "differences, base cues and arm. We hold out all cases sharing the target pair or voice.",
         minimum_gain=MIN_GAIN,
         selection_sha256=sha256((out/"selections.json").read_bytes()).hexdigest(),
         whisper_used_in_selection=False))


def grade(root):
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows = load(root/"audio.json")
    path = root/"whisper.json"
    try:
        whisper_grades(rows,path,"small.pt","mps")
    except RuntimeError:
        whisper_grades(rows,path,"small.pt","cpu")


def prepare_anchors(bank,out):
    from media_library.unified_speech_strategy import capture_reference
    from media_library.unified_speech_word_repair import inventory

    _, voices = inventory()
    rows = [row for row in load(bank/"audio.json") if row["voice_index"] in (5,48)]
    out.mkdir(parents=True,exist_ok=False)

    def capture(row):
        destination = out/f"{row['uid']}.wav"
        case = dict(uid=row["uid"],text=row["text"],voice=voices[row["voice_index"]]["name"],
                    group="stock-control",files={"stock":str(destination)},word=row["word"])
        capture_reference(case,destination)
        return case

    with ThreadPoolExecutor(max_workers=4) as pool:
        save(out/"audio.json",list(pool.map(capture,rows)))


def summarize_anchors(root):
    from media_library.unified_say_diagnostic_asr import tokens

    expected = {r["uid"]:r["word"] for r in load(root/"audio.json")}
    records = load(root/"whisper.json")
    targets = [tokens(r["transcript"])[-1:] == [expected[r["uid"]]] for r in records]
    scores = dict(cases=len(records),target_correct=sum(targets),
                  full_exact=sum(r["errors"]==0 for r in records))
    save(root/"scores.json",scores)
    print(scores,flush=True)


def summarize(root,audit):
    from media_library.unified_say_diagnostic_asr import tokens
    from media_library.unified_speech_strategy import audio
    from media_library.unified_speech_word_repair import RATE, emit

    selection_file = root/"selections.json"
    expected_hash = load(root/"protocol.json")["selection_sha256"]
    if sha256(selection_file.read_bytes()).hexdigest()!=expected_hash:
        raise ValueError("The frozen selection manifest changed")
    selections = load(selection_file)
    graphs = {row["uid"]:row["candidate_margins"] for row in load(audit/"measurements.json")}
    w = {(r["uid"],r["arm"]):r for r in load(root/"whisper.json")}
    summary = {}
    rows = []
    for row in selections:
        uid = row["uid"]
        expected, alternate = row["word"],row["alternate"]
        candidates = {}
        for arm in ARMS:
            grade = w[uid,arm]
            transcript = tokens(grade["transcript"])
            favor = transcript[-1] if transcript and transcript[-1] in (expected,alternate) else None
            candidates[arm] = dict(whisper_correct=favor==expected,whisper_other=favor==alternate,
                                   whisper_exact=grade["errors"]==0,whisper_transcript=grade["transcript"],
                                   grapheme_correct=graphs[uid][arm]["grapheme"]>0,
                                   grapheme_margin=graphs[uid][arm]["grapheme"])
        applied = {key:candidates[arm] for key,arm in row["selection"].items()}
        rows.append(dict(uid=uid,word=expected,phone=row["phone"],voice=row["voice_index"],
                         pair_id=row["pair_id"],selected=row["selection"],applied=applied,candidates=candidates))
    for policy in POLICIES:
        evaluated = [row["applied"][policy] for row in rows]
        baseline = [row["applied"]["base"] for row in rows]
        summary[policy] = {key:sum(item[key] for item in evaluated)
                          for key in ("whisper_correct","whisper_other","whisper_exact","grapheme_correct")}
        summary[policy].update(whisper_rescues=sum(not a["whisper_correct"] and b["whisper_correct"]
                                                  for a,b in zip(baseline,evaluated,strict=True)),
                               whisper_regressions=sum(a["whisper_correct"] and not b["whisper_correct"]
                                                       for a,b in zip(baseline,evaluated,strict=True)),
                               switches=sum(r["selected"][policy]!="base" for r in rows),
                               whisper_correct_by_phone={
                                   ph:sum(r["applied"][policy]["whisper_correct"] for r in rows if r["phone"]==ph)
                                   for ph in ("p","b")})
    possible = sum(any(item["whisper_correct"] for item in row["candidates"].values()) for row in rows)
    transcripts = [tokens(record["transcript"]) for record in w.values()]
    diagnostics = dict(
        carrier_prefix_exact=sum(t[:3]==["we","can","say"] for t in transcripts),
        stops_at_carrier=sum(t==["we","can","say"] for t in transcripts),
        common_endings=Counter(t[-1] if t else "<empty>" for t in transcripts).most_common(12))
    clustered = {}
    pairs = sorted({r["pair_id"] for r in rows})
    for policy in POLICIES[1:]:
        difference = np.array([sum(int(r["applied"][policy]["whisper_correct"]) -
                                   int(r["applied"]["base"]["whisper_correct"])
                                   for r in rows if r["pair_id"]==pair) for pair in pairs])
        flips = np.array(list(product((-1,1),repeat=len(pairs))))
        possible_deltas = abs(flips @ difference)
        clustered[policy] = dict(paired_word_family_gains=difference.tolist(),
                                 two_sided_sign_flip_p=float(np.mean(possible_deltas>=abs(difference.sum()))))
    save(root/"cross-judge.json",rows)
    save(root/"scores.json",dict(cases=len(rows),policies=summary,whisper_hindsight_candidate_bound=possible,
         word_family_diagnostic=clustered,
         transcript_diagnostics=diagnostics,
         whisper_target="Last decoded token must match the intended word. Full exact transcript is also counted.",
         judge_roles="Grapheme CTC is a surrogate label for training. Whisper small transcribes independently and "
                     "was not used for any selected candidate or parameter.",
         status="Six word families share four voices. Sign-flips summarize family sensitivity rather than "
                "providing confirmatory inference. Neither automated transcript score is a human listening judgment."))
    listening = next((row for row in rows if row["selected"]["ranker"]!="base"),None)
    if listening:
        manifest = {r["uid"]:r for r in load(root/"audio.json")}
        paths = manifest[listening["uid"]]["files"]
        first = audio(paths["base"])
        second = audio(paths[listening["selected"]["ranker"]])
        emit(root/"listen-base-and-ranker.wav",np.concatenate((first,np.zeros(round(.35*RATE)),second)))
        save(root/"listening.json",dict(uid=listening["uid"],target=listening["word"],
                                      order=["base",listening["selected"]["ranker"]],
                                      sample_rule="First ranker switch in frozen manifest order."))
    print(summary,possible,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage",required=True)
    pre = sub.add_parser("prepare")
    for key in ("source","audit","out"):
        pre.add_argument(key,type=Path)
    scoring = sub.add_parser("grade")
    scoring.add_argument("out",type=Path)
    report = sub.add_parser("summarize")
    report.add_argument("out",type=Path)
    report.add_argument("audit",type=Path)
    anchors = sub.add_parser("prepare-anchors")
    anchors.add_argument("source",type=Path)
    anchors.add_argument("out",type=Path)
    anchor_report = sub.add_parser("summarize-anchors")
    anchor_report.add_argument("out",type=Path)
    args = parser.parse_args()
    if args.stage=="prepare":
        prepare(args.source,args.audit,args.out)
    elif args.stage=="grade":
        grade(args.out)
    elif args.stage=="summarize":
        summarize(args.out,args.audit)
    elif args.stage=="prepare-anchors":
        prepare_anchors(args.source,args.out)
    else:
        summarize_anchors(args.out)
