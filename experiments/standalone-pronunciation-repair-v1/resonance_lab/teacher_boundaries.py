"""Transfer independently timed eSpeak phone events to local training recordings."""
import argparse
from collections import defaultdict
import ctypes as c
from pathlib import Path

import mlx.core as mx
import numpy as np
from scipy.signal import resample_poly

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import infer, save, train
from .phoneme_production import Controller, LEXICON, SEED, features
from .word_production import AcousticProduction, BANK, FRAMES, WIDTH, frame_features, sentence


class EventID(c.Union):
    _fields_ = [("number", c.c_int), ("name", c.c_char_p), ("string", c.c_char * 8)]


class Event(c.Structure):
    _fields_ = [(name, c.c_int) for name in ("kind", "uid", "textpos", "length", "audio_ms", "sample")] + [
        ("user", c.c_void_p), ("id", EventID)]


class Teacher:
    def __init__(self, library, *, seed=None):
        lib = c.CDLL(str(library))
        self.rate = lib.espeak_Initialize(2, 0, None, 1)
        if self.rate <= 0 or lib.espeak_SetVoiceByName(b"en-us") != 0:
            raise RuntimeError("Could not initialize the eSpeak training teacher")
        if seed is not None:
            lib.espeak_ng_SetRandSeed.argtypes = [c.c_long]
            lib.espeak_ng_SetRandSeed.restype = c.c_int
            if lib.espeak_ng_SetRandSeed(seed) != 0:
                raise RuntimeError("Could not seed the eSpeak training teacher")
        callback = c.CFUNCTYPE(c.c_int, c.POINTER(c.c_short), c.c_int, c.POINTER(Event))

        @callback
        def receive(wave, count, events):
            if count and wave:
                self.samples.append(np.ctypeslib.as_array(wave, shape=(count,)).copy())
            if events:
                for event in events:
                    if event.kind == 0:
                        break
                    if event.kind == 7:
                        self.phones.append((event.audio_ms, event.id.string.decode("utf-8")))
            return 0

        self.callback = receive
        lib.espeak_SetSynthCallback(receive)
        lib.espeak_Synth.argtypes = [c.c_char_p, c.c_size_t, c.c_uint, c.c_int, c.c_uint,
                                    c.c_uint, c.POINTER(c.c_uint), c.c_void_p]
        self.lib = lib

    def word(self, word):
        self.samples, self.phones = [], []
        text = word.encode()
        result = self.lib.espeak_Synth(text, len(text)+1, 0, 1, 0, 1, None, None)
        if result != 0 or not self.samples:
            raise RuntimeError(f"No teaching waveform for {word}")
        raw = np.concatenate(self.samples)
        wave = timing.trim_unit(resample_poly(raw, repair.RATE, self.rate).astype(np.int16))
        # Express event times in the trimmed waveform's coordinates.
        pcm = resample_poly(raw, repair.RATE, self.rate).astype(np.int16)
        first, _ = timing.activity(pcm.astype(np.float64)/32768, .00022)
        first = max(0, first - round(.0025*repair.RATE))
        valid = [(max(0, ms*repair.RATE/1000-first), phone) for ms, phone in self.phones
                 if phone and not phone.startswith("_")]
        return frame_features(wave), [(min(FRAMES-1, round(pos/max(1,len(wave)-1)*(FRAMES-1))), phone)
                                       for pos, phone in valid]


def dtw(template, recorded):
    def normalize(x):
        spec = x[:, :WIDTH]
        return (spec-spec.mean(axis=0))/spec.std(axis=0).clip(min=.3)
    a, b = normalize(template), normalize(recorded)
    cost = np.mean((a[:, None, :]-b[None, :, :])**2, axis=-1)
    n, m = cost.shape
    total = np.full((n+1,m+1), np.inf)
    route = np.zeros((n,m),dtype=np.int8)
    total[0,0]=0
    for i in range(n):
        for j in range(max(0,i-11), min(m,i+12)):
            choices=(total[i,j],total[i,j+1]+.16,total[i+1,j]+.16)
            step=int(np.argmin(choices))
            total[i+1,j+1]=cost[i,j]+choices[step]
            route[i,j]=step
    path=[]
    i,j=n-1,m-1
    while i>=0 and j>=0:
        path.append((i,j))
        d=route[i,j]
        i-=d!=2
        j-=d!=1
    return np.array(path[::-1])


def ordered_edges(cuts):
    result=[0]
    for i, edge in enumerate(cuts[1:-1]):
        result.append(int(np.clip(edge, result[-1]+2, FRAMES-2*(len(cuts)-i-2))))
    return np.array([*result,FRAMES])


def canonical(phone):
    return phone.lstrip("'%,").replace(":", "")


def teacher_donors(lib, lexicon, held, *, seed=None):
    school=Teacher(lib, seed=seed)
    donors={}
    rejected={}
    words = sorted(lexicon) if seed is not None else lexicon
    for word in (word for word in words if word not in held):
        template, events=school.word(word)
        expected=[canonical(p) for p in lexicon[word]]
        observed=[canonical(p) for _,p in events]
        if expected!=observed:
            rejected[word]=dict(expected=expected, observed=observed)
        else:
            donors[word]=(template,ordered_edges([i for i,_ in events]+[FRAMES]))
    return donors, rejected


def transferred_edges(donor, measured):
    template, cuts = donor
    a, b = dtw(template, measured).T
    return ordered_edges([round(np.median(b[a==cut])) for cut in cuts[:-1]]+[FRAMES])


def prior_edges(phones, prior):
    weights=np.array([prior.get(p,1.) for p in phones])
    edges=np.rint(np.cumsum(2+weights/weights.sum()*(FRAMES-2*len(weights)))).astype(int)
    return ordered_edges(np.r_[0,edges])


def run(out, lib, recording_bank="carrier"):
    out.mkdir(exist_ok=False)
    mx.random.seed(SEED)
    baseline=Path("artifacts/resonance/phoneme-production-1")
    old=speech.load(baseline/"audio.json")
    held=set(speech.load(baseline/"protocol.json")["held_word_types"])
    lexicon=speech.load(LEXICON)
    donors, rejected = teacher_donors(lib, lexicon, held)
    save(out/"donor-audit.json",dict(accepted=sorted(donors),rejected=rejected,held=sorted(held)))
    assert len(donors)>=32, f"Too many pronunciation mismatches: {rejected}"
    samples=(repair.units(BANK) if recording_bank=="isolated"
             else connected.samples(BANK/"connected-word-bank"))
    voices=sorted(speech.load(BANK/"voices.json"))
    symbols=sorted({"#",*(p for units in lexicon.values() for p in units)})
    data, target = [], []
    priors=defaultdict(list)
    for (voice,word), pcm in sorted(samples.items()):
        if word not in donors:
            continue
        measured=frame_features(timing.trim_unit(pcm))
        transferred=transferred_edges(donors[word], measured)
        for phone,width in zip(lexicon[word],np.diff(transferred)):
            priors[phone].append(float(width*len(lexicon[word])/FRAMES))
        data.append(features(lexicon,symbols,voices,voice,("#",word,"#"),False,transferred))
        target.append(measured)
    prior={k:float(np.median(v)) for k,v in priors.items()}
    x=np.array(data)
    t=np.array(target)
    center=t.mean(axis=(0,1))
    scale=t.std(axis=(0,1)).clip(min=.08)
    model=Controller(x.shape[-1],False)
    loss=train(model,x,(t-center)/scale,1600)
    model.save_weights(str(out/"teacher-aligned.safetensors"))
    np.savez(out/"normalization.npz",center=center,scale=scale)
    save(out/"duration-prior.json",prior)
    print(len(donors), "accepted training word types;", len(data), "voice/word recordings; loss", loss, flush=True)
    fresh={r["uid"]:r for r in speech.load(BANK/"fresh-50/candidates.json")}
    renderer=AcousticProduction()
    manifest=[]
    for i,r in enumerate(old):
        row=fresh[r["uid"]]
        voice=row["voice_index"]
        rows=[]
        for word in repair.tokenise(row["text"]):
            phones=lexicon[word]
            cuts=prior_edges(phones, prior)
            rows.append(features(lexicon,symbols,voices,voice,("#",word,"#"),False,cuts))
        controls=iter(infer(model,np.asarray(rows))*scale+center)
        wave=sentence(renderer,row,lambda _:next(controls),i)
        file=out/f'{row["uid"]}-teacher-aligned.wav'
        repair.emit(file,wave)
        manifest.append(dict(r,files={"say":r["files"]["say"],"recorded":r["files"]["recorded"],"teacher-aligned":str(file)}))
    save(out/"audio.json",manifest)
    save(out/"protocol.json",dict(held=sorted(held),training_recordings=len(data),recording_bank=recording_bank,
               source="eSpeak phone event supervision with constrained spectral DTW; teacher generated non-held vocabulary only.",
               inference_tts_calls=0, waveform_lookups_at_inference=0, unobserved_phones=sorted(set(symbols)-set(prior)-{"#"})))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    p.add_argument("--library",type=Path,required=True)
    p.add_argument("--recording-bank",choices=("carrier","isolated"),default="carrier")
    a=p.parse_args()
    run(a.out,a.library,a.recording_bank)
