"""Calibrate reference-free phone error localization on reciprocal native contrasts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter, resample_poly, sosfiltfilt

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE, time_scale, tokenise
from .final_stop_shape import pcm

PAIRS = (("bat","pat"),("coat","goat"),("fine","vine"),("seal","zeal"),
         ("bet","bit"),("cat","cut"),("cap","cup"),("look","luck"),
         ("map","mat"),("seat","seed"),("back","bag"),("rim","ring"))
VOICES = ("Ava (Premium)","Nathan (Enhanced)","Daniel","Samantha")
PAD = 960
LOWPASS = butter(6,2200,fs=RATE,output="sos")
FADE = round(.004*RATE)


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def capture(out):
    from media_library.unified_say_collect import speak, trim

    folder = out/"native"
    folder.mkdir(parents=True,exist_ok=True)
    rows = []
    for i,pair in enumerate(PAIRS):
        for v,voice in enumerate(VOICES):
            if v<2 and i%4>=2:
                continue
            for side,word in enumerate(pair):
                uid = f"pair-{i}-{v}-{side}"
                rows.append(dict(uid=uid,pair=i,side=side,voice=voice,voice_index=v,word=word,
                    text=f"We can say {word}.",split="calibration" if v<2 else "test",
                    held_pair=i%4>=2,path=str(folder/f"{uid}.wav")))

    def collect(batch):
        pending = [r for r in batch if not Path(r["path"]).exists()]
        if not pending:
            return
        with TemporaryDirectory() as temp:
            try:
                signals = speak(pending[0]["voice"],pending,Path(temp))
                if len(signals)!=len(pending):
                    raise ValueError("Unexpected number of recordings")
            except ValueError:
                signals = [speak(r["voice"],[r],Path(temp))[0] for r in pending]
        for row,raw in zip(pending,signals,strict=True):
            signal = resample_poly(trim(raw).astype(np.float64),1,2)
            write(row["path"],RATE,np.rint(signal.clip(-32768,32767)).astype(np.int16))

    batches = []
    for v in range(len(VOICES)):
        same = [r for r in rows if r["voice_index"]==v]
        batches.extend(same[i:i+6] for i in range(0,len(same),6))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(collect,batches))
    for row in rows:
        row["sha256"] = digest(row["path"])
    save(out/"native.json",rows)


def words(out):
    from media_library.unified_speech_say_timing import Aligner, timeline

    align = Aligner()
    folder = out/"words"
    folder.mkdir(exist_ok=True)
    entries = []
    for row in load(out/"native.json"):
        if digest(row["path"])!=row["sha256"]:
            raise ValueError(f"Changed teacher WAV {row['uid']}")
        full = pcm(row["path"])
        start,stop = timeline(full/32768,align.boundaries(row["path"],tokenise(row["text"])))[-1]
        path = folder/f"{row['uid']}.wav"
        write(path,RATE,full[start:stop])
        entries.append(dict(row,word_file=str(path),word_sha256=digest(path),stock_interval=[start,stop]))
    save(out/"words.json",entries)


class Observer:
    def __init__(self):
        import torch
        from transformers import Wav2Vec2FeatureExtractor,Wav2Vec2ForCTC
        from huggingface_hub import hf_hub_download
        from .phone_feedback_score import MODEL, REVISION

        torch.set_num_threads(3)
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.extractor = Wav2Vec2FeatureExtractor.from_pretrained(MODEL,revision=REVISION,local_files_only=True)
        self.model = Wav2Vec2ForCTC.from_pretrained(MODEL,revision=REVISION,local_files_only=True).eval().to(self.device)
        self.codes = load(Path(hf_hub_download(MODEL,"vocab.json",revision=REVISION,local_files_only=True)))
        self.symbols = {i:p for p,i in self.codes.items()}
        self.blank = self.model.config.pad_token_id
        self.receptive,self.stride = 1,1
        for width,stride in zip(self.model.config.conv_kernel,self.model.config.conv_stride,strict=True):
            self.receptive += (width-1)*self.stride
            self.stride *= stride

    def emissions(self,signal):
        import torch

        audio = np.pad(resample_poly(signal.astype(np.float32)/32768,640,441),PAD)
        encoded = self.extractor(audio,sampling_rate=16000,return_tensors="pt")
        with torch.inference_mode():
            return self.model(**{k:v.to(self.device) for k,v in encoded.items()}).logits.cpu()[0].log_softmax(-1)

    def positions(self,length):
        return (np.arange(length)*self.stride+(self.receptive-1)/2-PAD)*RATE/16000


def phone_bounds(observer,emissions,phones,size):
    from .phone_clock_oracle import forced_path

    path = forced_path(emissions.numpy(),[observer.codes[p] for p in phones],observer.blank)
    positions = observer.positions(len(path))
    spans = [positions[path==2*i+1] for i in range(len(phones))]
    middle = [round((a[-1]+b[0])/2) for a,b in zip(spans[:-1],spans[1:],strict=True)]
    edges = [0,*np.clip(middle,1,size-1).tolist(),size]
    if min(np.diff(edges))<=2*FADE:
        raise ValueError("A phoneme region is too short for the edit")
    return edges


def replace(signal,start,stop,donor):
    length = stop-start
    fade = min(FADE,length//3)
    if fade<1:
        raise ValueError("Insufficient samples for edit")
    blend = np.ones(length)
    blend[:fade] = .5-.5*np.cos(np.linspace(0,np.pi,fade))
    blend[-fade:] = blend[:fade][::-1]
    output = signal.copy()
    output[start:stop] = np.rint((signal[start:stop]*(1-blend)+donor*blend).clip(-32768,32767)).astype(np.int16)
    return output


def prepare(out):
    from .donor_phone_audit import pronunciations

    observer = Observer()
    rows = load(out/"words.json")
    lex = pronunciations(sorted({r["word"] for r in rows}),observer.codes)
    originals = {}
    for row in rows:
        if digest(row["word_file"])!=row["word_sha256"]:
            raise ValueError(f"Changed word recording {row['uid']}")
        signal = pcm(row["word_file"])
        bounds = phone_bounds(observer,observer.emissions(signal),lex[row["word"]],len(signal))
        originals[row["pair"],row["voice_index"],row["side"]] = (row,signal,bounds)
    folder = out/"edits"
    folder.mkdir(exist_ok=True)
    manifest = []
    for (pair,voice,side),(row,sig,edges) in originals.items():
        other,donor,donor_edges = originals[pair,voice,1-side]
        phone = lex[row["word"]]
        alternate = lex[other["word"]]
        diff = [i for i,(a,b) in enumerate(zip(phone,alternate,strict=True)) if a!=b]
        if len(diff)!=1:
            raise ValueError(f"Not a one-phone pair: {row['word']} / {other['word']}")
        slot = diff[0]
        start,stop = edges[slot:slot+2]
        lo,hi = donor_edges[slot:slot+2]
        switched = time_scale(donor[lo:hi].astype(np.float64),stop-start)
        waveforms = {"local-swap":replace(sig,start,stop,switched),
                     "local-mute":replace(sig,start,stop,np.zeros(stop-start)),
                     "lowpass":np.rint(sosfiltfilt(LOWPASS,sig).clip(-32768,32767)).astype(np.int16)}
        files = {"clean":row["word_file"],"native-alternate":other["word_file"]}
        for arm,samples in waveforms.items():
            path = folder/f"{row['uid']}-{arm}.wav"
            write(path,RATE,samples)
            files[arm] = str(path)
            if arm.startswith("local") and (not np.array_equal(samples[:start],sig[:start])
                                            or not np.array_equal(samples[stop:],sig[stop:])):
                raise ValueError(f"Edited outside the intended interval: {row['uid']}/{arm}")
        manifest.append(dict(row,files=files,phones=phone,alternate=alternate,alternate_word=other["word"],
                             slot=slot,edited_samples=[start,stop],native_phone_edges=edges))
    save(out/"audio.json",manifest)
    save(out/"audio-hashes.json",{f"{r['uid']}/{a}":digest(path) for r in manifest for a,path in r["files"].items()})


def readout(observer,emissions,phones,alternate,size,prefixes=((),),offset=0,suffix=()):
    import torch
    from .phone_clock_oracle import forced_path
    from .phone_contrast_score import scores

    inventory = sorted(p for p in observer.codes if p!="|" and not p.startswith("<"))
    edits = [(i,p) for i,old in enumerate(phones) for p in inventory if p!=old]
    edits += [(i,None) for i in range(len(phones))]
    alternatives = []
    for pos,p in edits:
        hypothesis = list(phones)
        if p is None:
            del hypothesis[pos]
        else:
            hypothesis[pos] = p
        alternatives.append(hypothesis)
    all_phones = [phones,alternate,*alternatives]
    hypotheses = [[observer.codes[p] for p in (*prefix,*sequence,*suffix)]
                  for sequence in all_phones for prefix in prefixes]
    by_prefix = scores(emissions,len(emissions),hypotheses,observer.blank).reshape(-1,len(prefixes))
    likelihood = by_prefix.max(axis=1)
    candidate = int(np.argmax(likelihood[2:]))
    pos, proposed = edits[candidate]
    which = candidate+2 if proposed is not None else 0
    prefix_index = int(by_prefix[which].argmax())
    path_id = hypotheses[which*len(prefixes)+prefix_index]
    route = forced_path(emissions.numpy(),path_id,observer.blank)
    centers = observer.positions(len(route))
    present = centers[route==2*(len(prefixes[prefix_index])+pos)+1]
    time = float(np.median(present).clip(0,size-1))-offset
    greed = torch.unique_consecutive(emissions.argmax(-1)).tolist()
    greed = [observer.symbols[t] for t in greed if t!=observer.blank]
    positions = []
    for index,expected in enumerate(phones):
        ranked = sorted((i for i,(slot,_) in enumerate(edits) if slot==index),
                        key=lambda i:likelihood[i+2],reverse=True)
        rank = 1+sum(1 for i in ranked if likelihood[i+2]>likelihood[0])
        positions.append(dict(slot=index,expected=expected,expected_rank=rank,alternatives=[dict(phone=edits[i][1],
                              margin=float(likelihood[i+2]-likelihood[0])) for i in ranked[:3]]))
    return dict(slot=pos,expected_phone=phones[pos],proposed_phone=proposed,center_sample=time,
                edit_margin=float(likelihood[candidate+2]-likelihood[0]),slots=positions,
                paired_margin=float(likelihood[1]-likelihood[0]),greedy_phones=greed)


def connected(out):
    rows = load(out/"audio.json")
    pairs = {(r["pair"],r["voice_index"],r["side"]):r for r in rows}
    folder = out/"connected"
    folder.mkdir(exist_ok=True)
    entries = []
    for row in rows:
        full = pcm(row["path"])
        start,stop = row["stock_interval"]
        other = pairs[row["pair"],row["voice_index"],1-row["side"]]
        paths = {"clean":row["path"],"native-alternate":other["path"]}
        for arm in ("local-swap","local-mute","lowpass"):
            changed = full.copy()
            changed[start:stop] = pcm(row["files"][arm])
            path = folder/f"{row['uid']}-{arm}.wav"
            write(path,RATE,changed)
            paths[arm] = str(path)
        offsets = {arm:(other["stock_interval"][0] if arm=="native-alternate" else start) for arm in paths}
        entries.append(dict(row,files=paths,offsets=offsets))
    save(out/"connected.json",entries)
    save(out/"connected-hashes.json",{f"{r['uid']}/{a}":digest(path) for r in entries for a,path in r["files"].items()})


def grade(out,context=False):
    observer = Observer()
    source = "connected" if context else "audio"
    rows = load(out/f"{source}.json")
    hashes = load(out/f"{source}-hashes.json")
    prefixes = (("w","iː","k","æ","n","s","eɪ"),("w","iː","k","ə","n","s","eɪ")) if context else ((),)
    cache = {}
    results = []
    for i,row in enumerate(rows,1):
        for arm,path in row["files"].items():
            if digest(path)!=hashes[f"{row['uid']}/{arm}"]:
                raise ValueError(f"Changed evaluation WAV: {row['uid']}/{arm}")
            if path not in cache:
                signal = pcm(path)
                cache[path] = observer.emissions(signal),len(signal)
            emissions,size = cache[path]
            offset = row["offsets"][arm] if context else 0
            stats = readout(observer,emissions,row["phones"],row["alternate"],size,prefixes,offset)
            results.append(dict(uid=row["uid"],arm=arm,**stats))
        if i%12==0:
            print(i,"/",len(rows),"panels scored",flush=True)
    save(out/("connected-grades.json" if context else "grades.json"),results)


def grade_connected(out):
    grade(out,True)


def open_grade(out):
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows = [dict(r,text=r["word"],group="test") for r in load(out/"audio.json") if r["split"]=="test"]
    path = out/"whisper.json"
    try:
        whisper_grades(rows,path,"base.en.pt","mps")
    except RuntimeError:
        whisper_grades(rows,path,"base.en.pt","cpu")


def report_for(out,context=False):
    rows = {r["uid"]:r for r in load(out/"audio.json")}
    expected = {(uid,a) for uid,r in rows.items() for a in r["files"]}
    raw = load(out/("connected-grades.json" if context else "grades.json"))
    results = {(r["uid"],r["arm"]):r for r in raw}
    if len(raw)!=len(expected) or results.keys()!=expected:
        raise ValueError("Incomplete phonetic results")
    calibration = [r["edit_margin"] for r in raw if rows[r["uid"]]["split"]=="calibration"
                   and r["arm"] in ("clean","lowpass")]
    calibration.sort(reverse=True)
    threshold = calibration[max(0,int(.10*len(calibration)))]
    report = dict(threshold=threshold,calibration_negatives=len(calibration),panel={})
    independent = {(r["uid"],r["arm"]):r for r in load(out/"whisper.json")}
    if independent.keys()!={(uid,a) for uid,r in rows.items() if r["split"]=="test" for a in r["files"]}:
        raise ValueError("Incomplete independent open grading")
    for cohort,subset in (
        ("calibration",[r for r in rows.values() if r["split"]=="calibration"]),
        ("test",[r for r in rows.values() if r["split"]=="test"]),
        ("test_held_pairs",[r for r in rows.values() if r["split"]=="test" and r["held_pair"]]),
    ):
        table = {}
        for arm in subset[0]["files"]:
            summary = []
            known_slot_top_three = 0
            flagged_top_three = 0
            for row in subset:
                r = results[row["uid"],arm]
                slot = row["slot"]
                selected = r["edit_margin"]>threshold
                proposed = None if arm=="local-mute" else row["alternate"][slot]
                time = row["edited_samples"][0]<=r["center_sample"]<row["edited_samples"][1]
                summary.append((selected,r["slot"]==slot,r["proposed_phone"]==proposed,
                                time,r["paired_margin"]>0))
                offered = {option["phone"] for option in r["slots"][slot]["alternatives"]}
                known_slot_top_three += proposed in offered
                flagged_top_three += selected and r["slot"]==slot and proposed in offered
            table[arm] = dict(total=len(summary),flagged=sum(a for a,_,_,_,_ in summary),
                flagged_slot=sum(a and b for a,b,_,_,_ in summary),
                flagged_exact_edit=sum(a and b and c for a,b,c,_,_ in summary),
                flagged_slot_in_edited_region=sum(a and b and t for a,b,_,t,_ in summary) if arm.startswith("local") else None,
                paired_prefers_alternate=sum(p for *_,p in summary),
                known_slot_top_three=known_slot_top_three,flagged_slot_top_three=flagged_top_three)
            if cohort!="calibration":
                words = [tokenise(independent[r["uid"],arm]["transcript"]) for r in subset]
                table[arm]["whisper_expected"] = sum(w==[r["word"]] for r,w in zip(subset,words,strict=True))
                table[arm]["whisper_alternate"] = sum(w==[r["alternate_word"]] for r,w in zip(subset,words,strict=True))
        report["panel"][cohort] = table
    return report


def summarize(out):
    isolated = report_for(out)
    whole = report_for(out,context=True)
    save(out/"scores.json",dict(isolated=isolated,connected=whole))
    print(dict(isolated=isolated["panel"]["test"],connected=whole["panel"]["test"]),flush=True)

    rows = {r["uid"]:r for r in load(out/"audio.json")}
    test = [r for r in rows.values() if r["split"]=="test"]
    demo = next(r for r in test if r["pair"]==8 and r["word"]=="map")
    order = ("clean","lowpass","local-mute","local-swap","native-alternate")
    pad = np.zeros(round(.4*RATE),dtype=np.int16)
    write(out/"listen-localization.wav",RATE,np.concatenate([
        v for arm in order for v in (pcm(demo["files"][arm]),pad)
    ]))
    phrase = next(r for r in load(out/"connected.json") if r["uid"]==demo["uid"])
    write(out/"listen-connected.wav",RATE,np.concatenate([
        v for arm in order for v in (pcm(phrase["files"][arm]),pad)
    ]))
    save(out/"listening.json",dict(uid=demo["uid"],word=demo["word"],alternate=demo["alternate_word"],order=order))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("capture","words","prepare","connected","grade","grade-connected","open-grade","summarize"))
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    globals()[args.stage.replace("-","_")](args.out)
