"""Audit word-repair decisions, inference cost, and independent candidate-set limits."""
import argparse
from pathlib import Path

from media_library.unified_speech_strategy import load,save

from .phonetic_repair import ARMS


def run(folder):
    decisions = load(folder/"decisions.json")
    held = set(load(folder/"protocol.json")["held_word_types"])
    all_full = load(folder/"router-full.json")
    router_full = {(r["uid"],r["arm"]):r["errors"] for r in all_full}
    report = dict(
        router=dict(fixed_edits=sum(router_full[uid,ARMS[0]] for uid in decisions),
                    whole_route_edits=sum(router_full[uid,s["whole_sentence"]] for uid,s in decisions.items()),
                    local_repair_edits=sum(s["patch_score"]["errors"] for s in decisions.values()),
                    whole_candidates=len(all_full),
                    additional_patch_candidates=sum(len(t["router_errors"]) for s in decisions.values() for t in s["trials"]),
                    attempted_patches=sum(len(s["attempted"]) for s in decisions.values()),
                    accepted_patches=sum(t["selected"] is not None for s in decisions.values() for t in s["trials"]))
    )
    for name,source in (("whisper","whisper-all.json"),("ctc","ctc-all.json")):
        rows = {(r["uid"],r["arm"]):r for r in load(folder/source)}
        oracle = [min(ARMS,key=lambda arm:rows[uid,arm]["errors"]) for uid in decisions]
        changes = {}
        for arm in ("whole-sentence-route","local-listening-repair"):
            pairs = [(rows[uid,ARMS[0]]["errors"],rows[uid,arm]["errors"]) for uid in decisions]
            changes[arm] = dict(better=sum(a>b for a,b in pairs),same=sum(a==b for a,b in pairs),
                                worse=sum(a<b for a,b in pairs))
        chosen = [rows[uid,arm] for uid,arm in zip(decisions,oracle,strict=True)]
        report[name] = dict(paired_against_fixed=changes, hindsight_best_sentence_candidate_edits=sum(r["errors"] for r in chosen),
                            same_hindsight_candidates_held_substitutions_and_deletions=sum(
                                edit[1] in held for r in chosen for kind in ("substitutions","deletions")
                                for edit in r[kind]))
    save(folder/"repair-audit.json",report)
    print(report,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    run(parser.parse_args().out)
