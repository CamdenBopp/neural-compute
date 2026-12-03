"""Fit clear recorded speech units to the timing of one complete say utterance."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.io.wavfile import read

from . import unified_speech_word_repair as repair
from .unified_speech_strategy import audio, capture_reference, load, save

RATE = repair.RATE


def loudness(signal):
    return uniform_filter1d(signal.astype(np.float64)**2, size=round(.009*RATE), mode="constant")


def activity(signal, threshold):
    energy = loudness(signal)
    active = np.flatnonzero(energy > energy.max()*threshold)
    if active.size == 0:
        raise ValueError("Silence where a spoken word was expected")
    return int(active[0]), int(active[-1])+1


def trim_unit(pcm):
    clip = pcm.astype(np.float64) / 32768
    start, stop = activity(clip, .00022)
    margin = round(.0025 * RATE)
    return clip[max(0,start-margin):min(len(clip),stop+margin)]


class Aligner:
    def __init__(self):
        import torch
        import torchaudio

        torch.set_num_threads(3)
        bundle = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
        self.labels = {label: i for i,label in enumerate(bundle.get_labels())}
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.network = bundle.get_model().eval().to(self.device)

    def boundaries(self, reference, words):
        import torch
        import torchaudio
        from .unified_say_diagnostic_asr import read_audio

        encoded = "|".join(words).upper()
        ids = torch.tensor([[self.labels[char] for char in encoded]],dtype=torch.int32)
        wav = read_audio(reference)
        with torch.inference_mode():
            prediction, length = self.network(wav.unsqueeze(0).to(self.device), torch.tensor([len(wav)],device=self.device))
            probability = prediction.cpu()[:,:int(length[0])].log_softmax(-1).contiguous()
            path, score = torchaudio.functional.forced_align(probability,ids)
            runs = torchaudio.functional.merge_tokens(path[0],score[0])
        if len(runs)!=len(encoded):
            raise ValueError("The aligner did not find each word in the full reference")
        positions = [(199.5 + 320*(runs[i-1].end-1+runs[i+1].start)/2)*RATE/16000
                     for i,char in enumerate(encoded) if char=="|"]
        return np.rint(positions).astype(int)


def timeline(reference, boundaries):
    """Snap word transitions to nearby quiet points and keep actual full-sentence pauses."""
    energy = loudness(reference)
    peak = energy.max()
    start, stop = activity(reference,.00023)
    starts, ends = [max(0,start-round(.004*RATE))], []
    quiet_edges = np.diff(np.r_[False,energy < peak*.0005,False]).nonzero()[0].reshape(-1,2)
    raw = np.r_[starts[0],boundaries,stop]
    for i, original in enumerate(boundaries,1):
        minimum = max(starts[-1]+round(.032*RATE), (raw[i-1]+original)//2)
        maximum = min((raw[i+1]+original)//2,stop-round(.032*RATE))
        if minimum >= maximum:
            raise ValueError("Word alignment produced an implausibly short interval")
        radius = round(.028*RATE)
        choices = np.arange(max(minimum,original-radius),min(maximum,original+radius)+1)
        if choices.size==0:
            choices = np.arange(minimum,maximum+1)
        ranking = np.log1p(energy[choices]/max(peak*.004,1e-10)) + .25*abs(choices-original)/radius
        split = int(choices[ranking.argmin()])
        pause = next(((int(left),int(right)) for left,right in quiet_edges
                      if left <= split < right and right-left >= round(.052*RATE)
                      and minimum <= left < right <= maximum),None)
        end, next_start = pause or (split,split)
        ends.append(end)
        starts.append(next_start)
    ends.append(min(len(reference),stop+round(.004*RATE)))
    return list(zip(starts,ends))


def place(text, voice, units, intervals, sample_count):
    """Overlap adjacent active speech while retaining pauses from the full reference."""
    output = np.zeros(sample_count, dtype=np.float64)
    weights = np.zeros(sample_count, dtype=np.float64)
    words = repair.tokenise(text)
    if len(words)!=len(intervals):
        raise ValueError("Every word must have a timing interval")
    max_half = round(.005*RATE)
    for i,(word,(start,stop)) in enumerate(zip(words, intervals)):
        half = min(max_half,(stop-start)//6)
        left = half if i and intervals[i-1][1]==start else 0
        right = half if i+1<len(words) and intervals[i+1][0]==stop else 0
        begin,end = start-left,stop+right
        signal = repair.time_scale(trim_unit(units[voice,word]),end-begin)
        envelope = np.ones(len(signal))
        enter = 2*left if left else min(round(.002*RATE),len(signal)//6)
        release = 2*right if right else min(round(.002*RATE),len(signal)//6)
        envelope[:enter] *= .5-.5*np.cos(np.linspace(0,np.pi,enter))
        envelope[-release:] *= .5-.5*np.cos(np.linspace(np.pi,0,release))
        output[begin:end] += signal*envelope
        weights[begin:end] += envelope
    return repair.normalized(output/np.maximum(weights,1))


def timing(text, voice, units, reference, aligner):
    signal = audio(reference)
    words = repair.tokenise(text)
    positions = aligner.boundaries(reference,words)
    spans = timeline(signal,positions)
    return place(text,voice,units,spans,len(signal)),spans


def run(archive):
    out = archive/"say-timing-test"
    out.mkdir(exist_ok=True)
    rows = load(archive/"audio.json")
    units = repair.units(archive)
    aligner = Aligner()
    records = []
    for row in rows:
        reference = Path(row["files"]["say"])
        signal,spans = timing(row["text"],row["voice_index"],units,reference,aligner)
        target = out/f"{row['uid']}-say-timing.wav"
        repair.emit(target,signal)
        assert len(read(reference)[1])==len(read(target)[1])
        records.append(dict(uid=row["uid"],voice=row["voice"],voice_index=row["voice_index"],
                            text=row["text"],group=row["group"],intervals=spans,
                            files={"say":str(reference),"say-timing":str(target)}))
        print(row["uid"],"matched complete reference timing",flush=True)
    save(out/"audio.json",records)


def generate(archive, text, voice, destination):
    _, voices = repair.inventory()
    index = next((i for i,row in enumerate(voices) if row["name"]==voice),None)
    if index not in load(archive/"voices.json"):
        raise ValueError("Choose a voice supported by the recorded word bank")
    units = repair.units(archive)
    missing = sorted({word for word in repair.tokenise(text) if (index,word) not in units})
    if missing:
        raise ValueError("Words outside the recorded bank: "+", ".join(missing))
    with TemporaryDirectory(dir=destination.parent) as tmp:
        reference = Path(tmp)/"full.wav"
        capture_reference({"text":text,"voice":voice},reference)
        signal,_=timing(text,index,units,reference,Aligner())
        repair.emit(destination,signal)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    actions=cli.add_subparsers(dest="action",required=True)
    actions.add_parser("test")
    render=actions.add_parser("render")
    render.add_argument("text")
    render.add_argument("voice")
    render.add_argument("destination",type=Path)
    args=cli.parse_args()
    if args.action=="test":
        run(args.archive)
    else:
        generate(args.archive,args.text,args.voice,args.destination)
