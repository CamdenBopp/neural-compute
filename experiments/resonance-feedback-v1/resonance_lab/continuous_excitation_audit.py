"""Audit text-only contrasts between frozen and persistent excitation."""
import argparse
from pathlib import Path

from media_library.unified_say_diagnostic_asr import tokens
from media_library.unified_speech_strategy import load,save


def run(folder,plan):
    extra=set(load(plan/"extra-pronunciations.json"))
    withheld=set(load(folder/"protocol.json")["held_word_types"])
    audit={}
    for judge,f in (("whisper","whisper.json"),("ctc","ctc-utterances.json")):
        rows=load(folder/f)
        fixed={r["uid"]:r for r in rows if r["arm"]=="phone-base-text"}
        summary={}
        for row in rows:
            arm=summary.setdefault(row["arm"],dict(
                edits=0,words=0,withheld=0,withheld_errors=0,registered=0,registered_errors=0,
                better=0,same=0,worse=0))
            arm["edits"]+=row["errors"]
            arm["words"]+=row["words"]
            for w in tokens(row["text"]):
                arm["withheld"]+=w in withheld
                arm["registered"]+=w in extra
            for kind in ("substitutions","deletions"):
                for hit in row[kind]:
                    arm["withheld_errors"]+=hit[1] in withheld
                    arm["registered_errors"]+=hit[1] in extra
            change=row["errors"]-fixed[row["uid"]]["errors"]
            arm["better" if change<0 else "worse" if change>0 else "same"]+=1
        audit[judge]=summary
    save(folder/"excitation-audit.json",audit)
    print(audit,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("plan",type=Path)
    args=parser.parse_args()
    run(args.out,args.plan)
