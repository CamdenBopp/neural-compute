"""Patch two listener-flagged pronunciations without changing the rest of either utterance."""
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read, write

from . import unified_speech_listener_repair as previous
from . import unified_speech_say_timing as timing
from . import unified_speech_word_repair as repair
from .unified_speech_strategy import audio, capture_reference, load, save

OUT = previous.OUT/"pronunciation"
SETTINGS = {
    "new-10": ("read", "reed", "Can he reed the name near the farm though she will walk to the lake?", 2),
    "new-17": ("map", "map", "We will stop near the map again, then walk to the gate.", 5),
}


def patch(original, donor, start, stop):
    target = original[start:stop].astype(np.float64) / 32768
    changed = repair.time_scale(donor,stop-start).copy()
    desired = np.linalg.norm(target) / max(np.linalg.norm(changed),1e-9)
    changed *= np.clip(desired,.70,1.42)
    blend = np.ones(len(changed))
    edge = round(.004*repair.RATE)
    fade = .5-.5*np.cos(np.linspace(0,np.pi,edge))
    blend[:edge],blend[-edge:] = fade,fade[::-1]
    chosen = changed*blend+target*(1-blend)
    output = original.copy()
    output[start:stop] = np.rint(np.clip(chosen,-.999,.999)*32768).astype(np.int16)
    assert np.array_equal(original[:start],output[:start])
    assert np.array_equal(original[stop:],output[stop:])
    return output


def run():
    OUT.mkdir(exist_ok=True)
    aligner = timing.Aligner()
    rows = [r for r in load(previous.BENCH/"candidates.json") if r["uid"] in SETTINGS]
    details, grades = {}, []
    for row in rows:
        uid = row["uid"]
        intended, carrier_word, text, token = SETTINGS[uid]
        words = repair.tokenise(text)
        assert words[token]==carrier_word
        carrier = OUT/f"{uid}-carrier.wav"
        if not carrier.exists():
            capture_reference(dict(text=text,voice=row["voice"]),carrier)
        wave = audio(carrier)
        spans = timing.timeline(wave,aligner.boundaries(carrier,words))
        a,b = spans[token]
        target_index = repair.tokenise(row["text"]).index(intended)
        start,stop = row["intervals"][target_index]
        baseline = previous.OUT/f"{uid}-manual.wav"
        rate,base = read(baseline)
        assert rate==repair.RATE and base.ndim==1
        edited = patch(base,wave[a:b],start,stop)
        output = OUT/f"{uid}-{intended}-touchup.wav"
        write(output,rate,edited)
        details[uid]=dict(text=row["text"],word=intended,carrier=text,carrier_word=carrier_word,
                          start_sample=start,end_sample=stop,changed_samples=int(np.count_nonzero(base!=edited)),
                          same_elsewhere=True,file=str(output))
        grades.append(dict(uid=uid,text=row["text"],voice=row["voice"],files={"touchup":str(output)}))
        print(uid,intended,round((stop-start)/rate*1000),"ms edit",flush=True)
    results = previous.Judge().grade(grades)
    for uid, result in results.items():
        details[uid]["word_checks"] = result
    save(OUT/"results.json",details)
    print(results,flush=True)


if __name__=="__main__":
    run()
