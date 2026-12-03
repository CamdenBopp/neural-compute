"""Select matched vocabulary words for targeted source/filter supervision."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import re
from subprocess import run

import numpy as np
from scipy.io.wavfile import write

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE, tokenise
from .final_stop_shape import pcm
from .standalone_context_generalization import SOURCE, VOICES

ARMS = ("targeted","matched")
FRAMES = ("Can we say {}?", "Did you say {}?", "She can say {}.", "We can hear {}.",
          "Can he read {}?", "They will say {}.", "Will you hear {}?", "We will read {}.")


def triples(phones):
    padded = ("#",*phones,"#")
    return set(zip(padded,padded[1:],padded[2:]))


def pronunciation_bank(words):
    result = run(["espeak-ng","-q","-v","en-us","--ipa=1","--sep=|","--stdin"],
                 input="".join(f"{word}.\n" for word in words),text=True,capture_output=True,check=True)
    return {word:tuple(p for p in re.sub("[ˈˌ]","",line).replace(" ","|").split("|") if p)
            for word,line in zip(words,result.stdout.splitlines(),strict=True)}


def matching_pairs(candidates, missing):
    effects = {word:triples(phones)&missing for word,phones in candidates.items()}
    targets = {word for word,effect in effects.items() if effect}
    controls = set(candidates)-targets
    pairs, used, covered = [], set(), set()
    for word in sorted(targets,key=lambda w:(-len(effects[w]),len(w),w)):
        added = effects[word]-covered
        if not added:
            continue
        phones = candidates[word]
        available = [c for c in controls-used if len(candidates[c])==len(phones)
                     and candidates[c][-1]==phones[-1]]
        if not available:
            continue
        def cost(c):
            overlap = sum((Counter(phones)&Counter(candidates[c])).values())
            return (-overlap,abs(len(c)-len(word)),c)
        matched = min(available,key=cost)
        pairs.append(dict(targeted=word,matched=matched,targeted_phones=phones,
                          matched_phones=candidates[matched],new_contexts=sorted(added)))
        used.add(matched)
        covered.update(added)
    return pairs,covered


def select(parent,transfer,out):
    import torch

    original = load(transfer / "phone-alignments.json")
    cases = load(parent / "audio.json")
    known = load(transfer / "protocol.json")["phones"]
    all_contexts = set().union(*(triples(r["phones"]) for r in cases))
    prior_contexts = set().union(*(triples(r["phones"]) for r in original if not r["validation"]))
    missing = all_contexts-prior_contexts
    held_words = {r["word"] for r in original+cases}
    held_pronunciations = {tuple(r["phones"]) for r in cases}
    words = torch.load(SOURCE.parent/"say-human-1"/"mixed.pt",weights_only=True)["words"]
    lexicon = pronunciation_bank(sorted(w for w in words if re.fullmatch("[a-z]{2,15}",w)))
    candidates = {w:p for w,p in lexicon.items() if p and w not in held_words and p not in held_pronunciations
                  and set(p)<=known.keys()}
    pairs,covered = matching_pairs(candidates,missing)
    if not pairs or not covered:
        raise ValueError("No additional contexts could be matched")
    archived = {tuple(tokenise(r["text"])) for r in load(SOURCE/"manifest.json")}
    archived.update(tuple(tokenise(r["text"])) for r in original+cases)
    out.mkdir(parents=True,exist_ok=True)
    save(out/"pair-plan.json",dict(pairs=pairs,missing=len(missing),covered=sorted(covered),
         covered_evaluation_words=sorted({r["word"] for r in cases if triples(r["phones"])&covered})))
    for role in ARMS:
        folder = out/role
        folder.mkdir(exist_ok=True)
        records = []
        for index,pair in enumerate(pairs):
            word = pair[role]
            for voice,(frame,phrase) in product((1,2,3),enumerate(FRAMES)):
                text = phrase.format(word)
                if tuple(tokenise(text)) in archived:
                    raise ValueError(f"Existing sentence would enter matched acquisition: {text}")
                records.append(dict(uid=f"{role}-{index:02d}-{voice}-{frame}",voice=VOICES[voice],
                    voice_index=voice,word=word,text=text,phones=pair[f"{role}_phones"],validation=False))
        save(folder/"capture-plan.json",records)
    print(len(pairs),"matched pairs covering",len(covered),"of",len(missing),"missing phone triples",flush=True)


def capture(panel,out):
    from .standalone_coda_repair import archived_model
    from .standalone_lexical_adaptation import capture_plan

    _,module,_ = archived_model(panel)
    for role in ARMS:
        folder = out/role
        records = load(folder/"capture-plan.json")
        capture_plan(module,records,folder)
        save(folder/"archive-plan.json",records)


def audit_teacher(out):
    from .phone_contrast_score import run as score

    pairs = load(out/"pair-plan.json")["pairs"]
    pad = round(.08*RATE)
    folder = out/"teacher-audit"
    folder.mkdir(exist_ok=True)
    records = []
    for role, other in zip(ARMS,reversed(ARMS),strict=True):
        specs = {p[role]:p for p in pairs}
        for row in load(out/role/"archive-spans.json"):
            pair = specs[row["word"]]
            wave = pcm(row["path"])[row["start"]:row["stop"]]
            path = folder/f"{row['uid']}.wav"
            write(path,RATE,np.pad(wave,pad))
            records.append(dict(row,pair_id=pairs.index(pair),expected=pair[f"{role}_phones"],
                alternate=pair[other],competitor=pair[f"{other}_phones"],prefix_options=[[]],files={role:str(path)}))
    save(folder/"audio.json",records)
    score(folder,folder,folder/"scores",synthetic_only=True,match_arm="targeted",exact_lengths=True,audit_outputs=True)


def realized_contexts(out):
    from .donor_phone_audit import distance

    folder = out/"teacher-audit"
    cases = {r["uid"]:r for r in load(folder/"audio.json")}
    records = load(folder/"scores"/"grades.json")
    plan = load(out/"pair-plan.json")
    if len(records)!=len(cases) or {r["uid"] for r in records}!=cases.keys():
        raise ValueError("Incomplete teacher audit")
    wanted = {tuple(t) for t in plan["covered"]}
    report = {}
    for role in ARMS:
        selected = [r for r in records if r["arm"]==role]
        phones = [r["greedy_phones"] for r in selected]
        expected = [cases[r["uid"]]["expected"] for r in selected]
        hits = Counter(t for form in phones for t in triples(form)&wanted)
        report[role] = dict(clips=len(selected),reciprocal_correct=sum(r["correct"] for r in selected),
            greedy_exact=sum(a==b for a,b in zip(phones,expected,strict=True)),
            greedy_phone_edits=sum(distance(a,b) for a,b in zip(phones,expected,strict=True)),
            reference_phones=sum(map(len,expected)),covered_triples=[dict(triple=t,clips=n) for t,n in sorted(hits.items())])
    save(out/"teacher-realized-contexts.json",report)


def compare(out):
    plans = load(out/"pair-plan.json")
    grades = {role:load(out/role/"scores.json") for role in ARMS}
    phones = {role:load(out/role/"phone-contrasts"/"scores.json") for role in ARMS}
    covered = set(plans["covered_evaluation_words"])
    samples = {role:load(out/role/"audio.json") for role in ARMS}
    split_scores, joint = {}, {}
    for role in ARMS:
        rows = {r["uid"]:r for r in samples[role]}
        split_scores[role] = {}
        exact_sets = []
        for judge in ("whisper","grapheme"):
            exact = set()
            grades_for_judge = load(out/role/f"{judge}.json")
            for record in grades_for_judge:
                row = rows[record["uid"]]
                if tokenise(record["transcript"])[-1:]!=[row["word"]]:
                    continue
                exact.add((record["uid"],record["arm"]))
                group = ("covered" if row["word"] in covered else "other")
                counts = split_scores[role].setdefault(judge,{}).setdefault(record["arm"],Counter())
                counts[group] += 1
            exact_sets.append(exact)
        joint[role] = set.intersection(*exact_sets)
    rows = {r["uid"]:r for r in samples["targeted"]}
    paired = {}
    for arm in next(iter(rows.values()))["files"]:
        targeted = {u for u,a in joint["targeted"] if a==arm}
        matched = {u for u,a in joint["matched"] if a==arm}
        paired[arm] = dict(targeted_only=sorted(targeted-matched),matched_only=sorted(matched-targeted))
    denominator = Counter("covered" if r["word"] in covered else "other" for r in rows.values())
    report = dict(pairs=len(plans["pairs"]),covered=plans["covered"],scores=grades,phone_scores=phones,
                  split_final_matches=split_scores,split_denominators=denominator,paired_joint=paired)
    save(out/"comparison.json",report)

    candidates = [r for r in rows.values() if r["word"] in covered and r["cohort"]=="unseen_word"]
    demo = next((r for r in candidates if r["uid"] in paired["project-wide-9123"]["targeted_only"]),candidates[0])
    matched = next(r for r in samples["matched"] if r["uid"]==demo["uid"])
    order = ((demo,"project-9123"),(matched,"project-wide-9123"),(demo,"project-wide-9123"),
             (matched,"world-wide-9123"),(demo,"world-wide-9123"),(demo,"stock"))
    pause = np.zeros(round(.5*RATE),dtype=np.int16)
    paths = [row["files"][arm] for row,arm in order]
    write(out/"listen-targeted-contexts.wav",RATE,np.concatenate([
        part for path in paths for part in (pcm(path),pause)
    ]))
    save(out/"listening.json",dict(uid=demo["uid"],text=demo["text"],paths=paths,
        order=["baseline project","matched project","targeted project","matched WORLD","targeted WORLD","stock"]))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("select","capture","audit-teacher","realized-contexts","compare"))
    parser.add_argument("parent",type=Path)
    parser.add_argument("transfer",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--panel",type=Path,default=Path("artifacts/resonance/standalone-context-generalization-1"))
    args = parser.parse_args()
    if args.stage=="select":
        select(args.parent,args.transfer,args.out)
    elif args.stage=="capture":
        capture(args.panel,args.out)
    elif args.stage=="audit-teacher":
        audit_teacher(args.out)
    elif args.stage=="realized-contexts":
        realized_contexts(args.out)
    else:
        compare(args.out)
