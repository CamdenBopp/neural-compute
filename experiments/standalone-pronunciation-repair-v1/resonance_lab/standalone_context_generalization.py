"""Check frozen sentence checkpoints on word-matched syntactic changes."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib import import_module
from itertools import product
from pathlib import Path
import sys

import numpy as np
from scipy.io.wavfile import write

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE
from .final_stop_shape import pcm

SOURCE = Path("artifacts/source_filter/six-thousand")
VOICES = ("LJ Speech","Ava (Premium)","Nathan (Enhanced)","Daniel")
FAMILIES = {"action":2,"put":4}
SALT = "standalone-context-permutation-1"
PER_FAMILY = 6


def choose(source):
    collector=import_module("collect")
    held=load(source/"manifest.json")
    archive={tuple(collector.tokens(row["text"])) for row in held}
    prior=[
        "contrast-groups/manifest.json","artifact-scale/manifest.json","lj-limited-1/plan.json",
        "dectalk-sentences-1/manifest.json","dectalk-sentences-plus-1000/manifest.json",
        "corpus-scale-1/manifest.json",
    ]
    for item in prior:
        archive.update(tuple(collector.tokens(row if isinstance(row,str) else row["text"]))
                       for row in load(source.parent/item))
    all_train=[collector.tokens(row["text"]) for row in held if row["split"]=="train"]
    vocabulary={word for words in all_train for word in words}
    trigrams=Counter(tuple(parts[i:i+3]) for parts in all_train for i in range(len(parts)-2))

    def alternate(sentence, punctuation):
        words=collector.tokens(sentence)
        return " ".join((words[1].capitalize(),words[0],*words[2:]))+punctuation

    def seen_fraction(sentence):
        words=collector.tokens(sentence)
        windows=[tuple(words[i:i+3]) for i in range(len(words)-2)]
        return sum(trigrams[w]>0 for w in windows)/len(windows)

    selected=[]
    for family,index in FAMILIES.items():
        template,*slots=collector.patterns[index]
        acceptable=[]
        for fill in product(*slots):
            familiar=template.format(*fill).capitalize()
            if familiar.endswith("?"):
                question,statement=familiar,alternate(familiar,".")
                familiar_syntax="question"
            else:
                question,statement=alternate(familiar,"?"),familiar
                familiar_syntax="statement"
            q,s=map(collector.tokens,(question,statement))
            if not set(q)<=vocabulary or tuple(q) in archive or tuple(s) in archive:
                continue
            if Counter(q)!=Counter(s):
                raise ValueError(f"Word identities differ in {question} / {statement}")
            acceptable.append(dict(family=family,question=question,statement=statement,
                                   familiar_syntax=familiar_syntax,
                                   question_trigram_coverage=seen_fraction(question),
                                   statement_trigram_coverage=seen_fraction(statement)))
        acceptable.sort(key=lambda row:sha256((SALT+row["question"]).encode()).digest())
        if len(acceptable)<PER_FAMILY:
            raise ValueError(f"Not enough held-out pairs in family {family}")
        selected.extend(acceptable[:PER_FAMILY])
    return selected


def prepare(out):
    root=SOURCE.resolve()
    sys.path.insert(0,str(root))
    module=import_module("synth6000")
    model=module.Synth()
    if module.rate!=RATE:
        raise ValueError("Unexpected sample rate")
    cases=choose(root)
    out.mkdir(parents=True,exist_ok=False)
    save(out/"prompt-pairs.json",cases)
    checks=[]
    for row in load(root/"manifest.json"):
        if row["split"]!="fresh":
            continue
        for arm in ("after","weights"):
            wave=np.rint(model.render(row["text"],row["voice"],weights_only=arm=="weights")*32767).astype(np.int16)
            old=pcm(root/arm/f"{row['id']}.wav")
            same=wave.shape==old.shape and np.array_equal(wave,old)
            checks.append(dict(uid=row["id"],arm=arm,exact=bool(same),
                               max_sample_difference=int(np.max(abs(wave.astype(np.int32)-old.astype(np.int32))))
                               if wave.shape==old.shape else None))
    save(out/"archive-parity.json",checks)
    rows=[]
    for i,pair in enumerate(cases):
        for voice in (1,2,3):
            for syntax in ("question","statement"):
                text=pair[syntax]
                uid=f"{pair['family']}-{i:02}-{voice}-{syntax}"
                files={}
                for arm in ("weights","full"):
                    waveform=model.render(text,voice,weights_only=arm=="weights")
                    path=out/f"{uid}-{arm}.wav"
                    write(path,RATE,np.rint(np.clip(waveform,-1,1)*32767).astype(np.int16))
                    files[arm]=str(path)
                rows.append(dict(uid=uid,pair_id=i,voice=VOICES[voice],voice_index=voice,group=syntax,
                                 family=pair["family"],text=text,syntax=syntax,files=files,
                                 familiar_syntax=pair["familiar_syntax"]))
    save(out/"audio.json",rows)
    save(out/"protocol.json",dict(
        checkpoint=str(root/"weights.pt"),sha256=sha256((root/"weights.pt").read_bytes()).hexdigest(),
        cases=len(rows),pairs=len(cases),seed_salt=SALT,voice_indices=[1,2,3],parity_rows=len(checks),
        design="Each pair draws one form from a known training template and recasts it by swapping "
               "the initial auxiliary and subject and changing punctuation. "
               "Both forms exclude any exact match in the six-thousand manifest or named ancestor corpora.",
        evaluation="Frozen weights, learned timing unchanged, no reference timing or recordings. "
                   "The full mode uses its existing spectral detail bank.",
    ))


def summarize(out):
    from media_library.unified_say_diagnostic_asr import edits,tokens

    rows={r["uid"]:r for r in load(out/"audio.json")}
    grades={judge:load(out/f"{judge}.json") for judge in ("whisper","grapheme")}
    expected={(uid,arm) for uid,row in rows.items() for arm in row["files"]}
    summary={}
    exact={}
    for judge,records in grades.items():
        if len(records)!=len(expected) or {(r["uid"],r["arm"]) for r in records}!=expected:
            raise ValueError(f"Incomplete grades for {judge}")
        groups={}
        per_pair={}
        exact[judge]=set()
        for r in records:
            row=rows[r["uid"]]
            reference=tokens(row["text"])
            transcript=tokens(r["transcript"])
            alignment=edits(reference,transcript)
            word_errors=alignment["errors"]
            if word_errors==0:
                exact[judge].add((r["uid"],r["arm"]))
            key=(r["arm"],row["syntax"],row["family"])
            group=groups.setdefault(key,dict(cases=0,words=0,errors=0,exact=0,final_word_exact=0,
                                             other_word_sub_or_del=0))
            group["cases"]+=1
            group["words"]+=len(reference)
            group["errors"]+=word_errors
            group["exact"]+=int(word_errors==0)
            group["final_word_exact"]+=int(bool(transcript) and transcript[-1]==reference[-1])
            group["other_word_sub_or_del"]+=sum(
                event[0]>=2 for kind in ("substitutions","deletions") for event in alignment[kind]
            )
            condition="familiar" if row["syntax"]==row["familiar_syntax"] else "recast"
            per_pair.setdefault((r["arm"],row["pair_id"],row["voice_index"]),{})[condition]=word_errors
        comparison={}
        for (arm,_,_),pair in per_pair.items():
            stats=comparison.setdefault(arm,dict(paired_cases=0,recast_worse=0,recast_better=0,tied=0))
            stats["paired_cases"]+=1
            stats["recast_worse"]+=int(pair["recast"]>pair["familiar"])
            stats["recast_better"]+=int(pair["recast"]<pair["familiar"])
            stats["tied"]+=int(pair["recast"]==pair["familiar"])
        summary[judge]=dict(outcomes=[dict(arm=k[0],syntax=k[1],family=k[2],**v) for k,v in groups.items()],
                            matched_directions=comparison)
    parity=load(out/"archive-parity.json")
    joint=Counter((arm,rows[uid]["family"],rows[uid]["syntax"]==rows[uid]["familiar_syntax"])
                  for uid,arm in exact["whisper"] & exact["grapheme"])
    save(out/"scores.json",dict(archive_checks=len(parity),archive_identical=sum(r["exact"] for r in parity),
                               evaluations=summary,joint_exact=[
                                   dict(arm=arm,family=family,familiar=familiar,cases=joint[arm,family,familiar])
                                   for arm,family,familiar in product(("weights","full"),FAMILIES,(True,False))
                               ]))
    uid=next(uid for uid,row in rows.items() if row["family"]=="action" and row["voice_index"]==1
             and row["syntax"]=="statement")
    selected=rows[uid]
    recast=next(r for r in rows.values() if r["voice_index"]==1 and r["pair_id"]==selected["pair_id"]
                and r["syntax"]!=selected["syntax"])
    pause=np.zeros(round(.5*RATE),dtype=np.int16)
    write(out/"listen-familiar-recast.wav",RATE,np.concatenate([
        part for row in (selected,recast) for part in (pcm(row["files"]["full"]),pause)
    ]))
    save(out/"listening.json",[dict(uid=row["uid"],text=row["text"]) for row in (selected,recast)])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="stage",required=True)
    for stage in ("prepare","whisper","grapheme","summarize"):
        sub.add_parser(stage).add_argument("out",type=Path)
    args=parser.parse_args()
    if args.stage=="prepare":
        prepare(args.out)
    elif args.stage=="whisper":
        from media_library.unified_speech_fresh_benchmark import whisper_grades

        rows=load(args.out/"audio.json")
        try:
            whisper_grades(rows,args.out/"whisper.json","base.en.pt","mps")
        except RuntimeError:
            whisper_grades(rows,args.out/"whisper.json","base.en.pt","cpu")
    elif args.stage=="grapheme":
        from media_library.unified_say_diagnostic_asr import recognize_ctc

        save(args.out/"grapheme.json",recognize_ctc(load(args.out/"audio.json"),batch_exact_lengths=True))
    else:
        summarize(args.out)
