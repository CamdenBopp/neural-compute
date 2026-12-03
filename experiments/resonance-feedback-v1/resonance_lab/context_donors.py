"""Design disjoint candidate word banks for a targeted phone-context data comparison."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
from subprocess import run

from media_library.unified_speech_strategy import load, save

from .phoneme_production import LEXICON


def triples(phones):
    padded = ["#", *phones, "#"]
    return set(zip(padded,padded[1:],padded[2:]))


def pronounce(words):
    command = ["espeak-ng","-q","-v","en-us","-x","--sep=|","--stdin"]
    result = run(command, input="".join(f"{word}.\n" for word in words), text=True,
                 capture_output=True, check=True).stdout.splitlines()
    if len(result) != len(words):
        if len(words) == 1:
            return {}
        middle = len(words)//2
        return pronounce(words[:middle]) | pronounce(words[middle:])
    return {word:tuple(output.strip().split("|")) for word,output in zip(words,result,strict=True)
            if output.strip() and " " not in output.strip()}


def design(dictionary, protocol):
    # The word lists and speech checkpoints stay local. Only strings select donor candidates.
    lexicon = load(LEXICON)
    held = set(protocol["held_word_types"])
    training = set(protocol["training_word_types"])
    held_pronunciations = {tuple(lexicon[word]) for word in held}
    required = set().union(*(triples(lexicon[word]) for word in held))
    known_phones = {phone for word in training for phone in lexicon[word]}
    words = sorted({word for line in dictionary.read_text(errors="ignore").splitlines()
                    if (word:=line.strip()).isascii() and re.fullmatch(r"[a-z]{3,9}",word)
                    and word not in lexicon and not any(w in word or word in w for w in held)})
    candidate_cache = {}
    for start in range(0,len(words),384):
        for word, pronunciation in pronounce(words[start:start+384]).items():
            if all(p in known_phones for p in pronunciation) and pronunciation not in held_pronunciations:
                candidate_cache[word] = pronunciation
    grouped = defaultdict(list)
    matches = {}
    for word, pronunciation in candidate_cache.items():
        found = triples(pronunciation)&required
        if found:
            matches[word] = found
        else:
            grouped[len(pronunciation)].append(word)
    pairs = []
    covered = set()
    used = set()
    for target in sorted(matches, key=lambda w:(-len(matches[w]),len(w),w)):
        new = matches[target]-covered
        if not new:
            continue
        pronunciation = candidate_cache[target]
        comparison = [w for w in grouped[len(pronunciation)] if w not in used]
        if not comparison:
            continue
        control = min(comparison, key=lambda w:(-len(set(pronunciation)&set(candidate_cache[w])),
                                                abs(len(w)-len(target)),w))
        pairs.append(dict(target=target,target_phones=pronunciation,control=control,
                          control_phones=candidate_cache[control],added_contexts=sorted(new)))
        covered.update(new)
        used.add(control)
    return dict(pairs=pairs,required_contexts=len(required),covered_contexts=len(covered),
                misses=sorted(required-covered),candidates_screened=len(words),pronunciations_retained=len(candidate_cache),
                held=sorted(held),exclusions="No original vocabulary, held spellings and substrings, full held pronunciations, or new phones. "
                "Control donors add no target triples and match target phone count.")


def verify_events(plan, library):
    from .teacher_boundaries import Teacher, canonical

    teacher = Teacher(library)
    records = []
    for pair in plan["pairs"]:
        for role in ("target", "control"):
            word = pair[role]
            _, events = teacher.word(word)
            observed = [canonical(phone) for _, phone in events]
            expected = [canonical(phone) for phone in pair[f"{role}_phones"]]
            records.append(dict(word=word, role=role, accepted=observed==expected,
                                observed=observed, expected=expected))
    return records


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dictionary",type=Path)
    parser.add_argument("protocol",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--timed-library",type=Path)
    args=parser.parse_args()
    plan = design(args.dictionary,load(args.protocol))
    save(args.out,plan)
    if args.timed_library:
        save(args.out.with_name("context-donor-events.json"),verify_events(plan,args.timed_library))
