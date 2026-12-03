"""Replace period-final clips with word recordings extracted from connected speech."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory

import numpy as np
from scipy.signal import resample_poly

from . import unified_speech_say_timing as timing
from . import unified_speech_word_repair as repair
from .unified_speech_strategy import audio, capture_reference, load, save

COLORS = {"blue", "green", "pink", "red"}
VERBS = {"choose", "hear", "keep", "move", "pack", "put", "read", "say", "see", "get", "run",
         "stop", "turn", "walk"}
CARRIERS = {
    "can": ("They can see the green coat.", 1),
    "did": ("What did she see near the lake?", 1),
    "from": ("We can get the coat from the shop.", 5),
    "he": ("Can he see the green coat?", 1),
    "him": ("We can see him near the gate.", 3),
    "me": ("They can hear me near the gate.", 3),
    "near": ("We can stop near the lake.", 3),
    "she": ("Can she see the green coat?", 1),
    "that": ("We can see that green coat.", 3),
    "the": ("We can see the green coat.", 3),
    "them": ("We can see them near the gate.", 3),
    "then": ("They can stop then walk to the lake.", 3),
    "they": ("Can they see the green coat?", 1),
    "though": ("We can walk though they will run.", 3),
    "to": ("We can walk to the lake.", 3),
    "we": ("Can we see the green coat?", 1),
    "what": ("Did you hear what she will say?", 3),
    "will": ("We will see the green coat.", 1),
    "with": ("We can walk with them near the lake.", 3),
    "you": ("Can you see the green coat?", 1),
    "hear": ("We can hear the voice near the tree.", 2),
    "put": ("We can put the coat near the tree.", 2),
    "run": ("We can run near the lake.", 2),
    "stop": ("We can stop near the lake.", 2),
    "turn": ("We can turn near the lake.", 2),
    "walk": ("We can walk near the lake.", 2),
}


def carrier(word):
    if word in CARRIERS:
        text, index = CARRIERS[word]
    elif word in COLORS:
        text, index = f"We can see the {word} shirt near the tree.", 4
    elif word in VERBS:
        text, index = f"We can {word} the book near the tree.", 2
    else:
        text, index = f"We can see the {word} near the tree.", 4
    words = repair.tokenise(text)
    if words[index]!=word or not 0<index<len(words)-1:
        raise ValueError(f"Expected an interior example of {word} in {text}")
    return text, index


def capture(archive, examples=None, speakers=None):
    from .unified_say_collect import speak, trim

    bank = archive/"connected-word-bank"
    phrases = bank/"carriers"
    phrases.mkdir(parents=True,exist_ok=True)
    vocab, voices = repair.inventory()
    if speakers is None:
        speakers = load(archive/"voices.json")
    if examples is None:
        examples = {word:carrier(word) for word in vocab}
    vocab = list(examples)

    def batch(voice, words):
        name = voices[voice]["name"]
        pending = [w for w in words if not (phrases/f"{voice:03d}-{w}.wav").is_file()]
        if not pending:
            return
        items = [{"text":examples[w][0]} for w in pending]
        with TemporaryDirectory() as scratch:
            try:
                clips = speak(name,items,Path(scratch))
                if len(clips)!=len(items):
                    raise ValueError("Incomplete sentence batch")
            except (ValueError,TimeoutExpired):
                for word, item in zip(pending,items):
                    capture_reference(dict(item,voice=name),phrases/f"{voice:03d}-{word}.wav")
                return
            for word, raw in zip(pending,clips):
                signal = resample_poly(trim(raw).astype(np.float64),1,2)/32768
                repair.emit(phrases/f"{voice:03d}-{word}.wav",signal)

    tasks = [(v,vocab[i:i+6]) for v in speakers for i in range(0,len(vocab),6)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        for i,_ in enumerate(pool.map(lambda task:batch(*task),tasks),1):
            if i%10==0:
                print(i,"/",len(tasks),"carrier batches captured",flush=True)
    save(bank/"manifest.json",dict(voices=speakers,word_carriers=examples))
    return bank


def extract(bank):
    settings = load(bank/"manifest.json")
    align = timing.Aligner()
    for voice in settings["voices"]:
        path = bank/f"{voice:03d}.npz"
        if path.is_file():
            continue
        waveforms = {}
        for word, (text, index) in settings["word_carriers"].items():
            source = bank/"carriers"/f"{voice:03d}-{word}.wav"
            signal = audio(source)
            words = repair.tokenise(text)
            spans = timing.timeline(signal,align.boundaries(source,words))
            a,b = spans[index]
            if b-a < round(.032*repair.RATE):
                raise ValueError(f"Aligned unit is too short for {voice} {word}")
            segment = repair.normalized(signal[a:b])
            waveforms[word] = np.rint(segment*32767).astype("<i2")
        temp=path.with_suffix(".working.npz")
        np.savez_compressed(temp,**waveforms)
        temp.replace(path)
        print(voice,len(waveforms),"connected speech units extracted",flush=True)


def samples(bank):
    bank_data={}
    for voice in load(bank/"manifest.json")["voices"]:
        with np.load(bank/f"{voice:03d}.npz") as voice_units:
            bank_data.update({(voice,w):voice_units[w] for w in voice_units.files})
    return bank_data


def render_test(archive):
    out = archive/"connected-word-test"
    out.mkdir(exist_ok=True)
    rowset = load(archive/"say-timing-test"/"audio.json")
    bank = samples(archive/"connected-word-bank")
    for row in rowset:
        reference = row["files"]["say"]
        origin = row["files"]["say-timing"]
        signal = timing.place(row["text"],row["voice_index"],bank,row["intervals"],len(audio(reference)))
        path = out/f"{row['uid']}-connected-words.wav"
        repair.emit(path,signal)
        row["files"] = {"say":reference,"connected-words":str(path)}
        row["previous_isolated_units"] = origin
    save(out/"audio.json",rowset)
    print(len(rowset),"connected clips at the same full-sentence timing",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("action",choices=("capture","extract","test"))
    args=parser.parse_args()
    if args.action=="capture":
        capture(args.archive)
    elif args.action=="extract":
        extract(args.archive/"connected-word-bank")
    else:
        render_test(args.archive)
