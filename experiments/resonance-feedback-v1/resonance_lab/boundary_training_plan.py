"""Recover word boundary timestamps for the aligned connected-speech training archive."""
import argparse
from math import gcd
from pathlib import Path

from scipy.io.wavfile import read
from scipy.signal import resample_poly

from media_library import unified_speech_say_timing as timing
from media_library.unified_speech_strategy import load,save
from media_library.unified_speech_word_repair import RATE,tokenise

from .archive_word_segments import SOURCE,VOICES


def source_wave(file):
    rate,pcm=read(file)
    divisor=gcd(rate,RATE)
    return resample_poly(pcm.astype("float64")/32768,RATE//divisor,rate//divisor)


def run(selection,out):
    out.mkdir(parents=True,exist_ok=False)
    rows=load(selection)
    aligner=timing.Aligner()
    result=[]
    for i,row in enumerate(rows,1):
        source=SOURCE/"teachers"/f"{row['id']}.wav"
        wave=source_wave(source)
        boundaries=aligner.boundaries(source,tokenise(row["text"]))
        spans=timing.timeline(wave,boundaries)
        result.append(dict(uid=row["id"],text=row["text"],voice_index=VOICES[row["voice"]],
                           intervals=spans,reference=str(source)))
        if i%30==0:
            print(i,"aligned training utterances",flush=True)
    save(out/"training-timelines.json",result)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selection",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    run(args.selection,args.out)
