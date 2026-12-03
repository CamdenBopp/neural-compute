"""Check recorded donors against their own and their paired donor pronunciations."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library.unified_speech_strategy import load,save

from .teacher_boundaries import Teacher,dtw
from .word_production import WIDTH,frame_features


def distance(reference,observed):
    def standardized(data):
        bands = data[:,:WIDTH]
        return (bands-bands.mean(axis=0))/bands.std(axis=0).clip(min=.3)

    i,j = dtw(reference,observed).T
    return float(np.mean((standardized(reference)[i]-standardized(observed)[j])**2))


def run(plan,recordings,library):
    teacher = Teacher(library)
    pairs = load(plan)["pairs"]
    donor_templates = {pair[side]:teacher.word(pair[side])[0] for pair in pairs for side in ("target","control")}
    data = connected.samples(recordings/"connected-word-bank")
    evidence = []
    for pair in pairs:
        for role,other in (("target","control"),("control","target")):
            word = pair[role]
            for (voice,item),clip in sorted(data.items()):
                if item!=word:
                    continue
                measured = frame_features(timing.trim_unit(clip))
                intended = distance(donor_templates[word],measured)
                mismatch = distance(donor_templates[pair[other]],measured)
                evidence.append(dict(word=word,voice=voice,role=role,own_distance=intended,
                                     alternate_distance=mismatch,own_closer=intended<mismatch))
    save(recordings/"relative-pronunciation-audit.json",dict(
         method="Relative normalized spectral DTW on native and eSpeak waveforms. "
                "A closer intended template is acoustic support, not exact phone verification.",
         rows=evidence))
    print({role:(sum(r["own_closer"] for r in evidence if r["role"]==role),
                 sum(r["role"]==role for r in evidence)) for role in ("target","control")},flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("recordings",type=Path)
    parser.add_argument("--library",type=Path,required=True)
    args=parser.parse_args()
    run(args.plan,args.recordings,args.library)
