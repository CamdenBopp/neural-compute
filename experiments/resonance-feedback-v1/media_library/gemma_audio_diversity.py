"""Build matched additional transcripts with human or diverse stock speakers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re

import numpy as np


VOICES = (2,12,38,54,59)
SEED = 1719


def load(path):
    return json.loads(path.read_text())


def save(path,value):
    path.write_text(json.dumps(value,indent=2)+"\n")


def normalized(text):
    return " ".join(re.findall("[a-z0-9]+",text.lower()))


def prepare(base, lj, other, out, count):
    from media_library.unified_speech_strategy import capture_reference
    from media_library.unified_speech_word_repair import inventory
    from resonance_lab.vot_benchmark import tiers

    original = load(base/"manifest.json")
    known = {r["id"] for r in original}
    text_seen = {normalized(r["text"]) for r in original}
    prospective = []
    corpus = load(lj/"manifest.json")
    rng = np.random.default_rng(SEED)
    for index in rng.permutation(len(corpus)):
        row = corpus[index]
        text = normalized(row["text"])
        if row["split"]!="train" or row["id"] in known or text in text_seen:
            continue
        if not (35<=len(text)<=140):
            continue
        source = lj/"recordings"/f"{row['id']}.wav"
        if not source.is_file():
            raise ValueError(f"Missing selected LJ Speech clip {source}")
        prospective.append(dict(row,source=str(source)))
        text_seen.add(text)
        if len(prospective)==count:
            break
    if len(prospective)!=count:
        raise ValueError("Insufficient disjoint text for this experiment")
    _,voices = inventory()
    out.mkdir(parents=True,exist_ok=False)
    stock = out/"stock"
    stock.mkdir()

    def capture(pair):
        index,row = pair
        voice = VOICES[index%len(VOICES)]
        destination = stock/f"{row['id']}.wav"
        assay = dict(row,id="say-"+row["id"],human_id=row["id"],voice=voices[voice]["name"],
                     voice_index=voice,source=str(destination))
        capture_reference(assay,destination)
        return assay

    with ThreadPoolExecutor(max_workers=4) as pool:
        synthetic = list(pool.map(capture,enumerate(prospective)))
    assessment = []
    for clip in sorted(other.glob("test/*/*.TextGrid")):
        # Words tier only. The separate event-timing labels are not used.
        parts = tiers(clip)["words"]
        words = [word.lower() for _,_,word in parts if word.lower() not in ("","sil","sp")]
        focus = words[words.index("above")-1] if "above" in words else None
        assessment.append(dict(id="external-"+clip.stem,text=" ".join(words),split="test-external",
                               focus_word=focus,source=str(clip.with_suffix(".wav"))))
    if len(assessment)!=58:
        raise ValueError("The external evaluation fixture does not have 58 waveforms")
    save(out/"capture.json",dict(seed=SEED,matched_count=count,additional_human=prospective,
                                  additional_stock=synthetic,external_human=assessment,
                                  stock_training_voices=[voices[i]["name"] for i in VOICES],
                                  unseen_stock_test_voices=["Ava (Premium)","Samantha (English (US))"]))
    print(count,"matched additional transcripts and",len(assessment),"external human test clips",flush=True)


def extract(base,capture,out,device):
    from .gemma_qwen_features import AudioEncoder, wave

    rows = load(base/"manifest.json")
    receipt = load(capture/"capture.json")
    features = AudioEncoder(device,"hidden")
    out.mkdir(parents=True,exist_ok=False)
    encoded = out/"new-features"
    encoded.mkdir()
    additions = {}
    for field in ("additional_human","additional_stock","external_human"):
        additions[field] = []
        for i,row in enumerate(receipt[field],1):
            if field=="external_human" and "focus_word" not in row:
                words = row["text"].split()
                row = dict(row,focus_word=words[words.index("above")-1] if "above" in words else None)
            sequence = wave(row["source"])
            hidden = features(sequence)
            path = encoded/f"{row['id']}.npy"
            np.save(path,hidden,allow_pickle=False)
            additions[field].append(dict(row,features=str(path),audio_tokens=len(hidden),
                                          duration_seconds=len(sequence)/16000))
            if i%48==0:
                print(f"{field}: {i}/{len(receipt[field])} encoded",flush=True)
    for name,field in (("base",None),("human","additional_human"),("mixed","additional_stock")):
        case = out/name
        case.mkdir()
        manifest = rows + additions["external_human"]
        if field is not None:
            manifest += additions[field]
        payload = json.dumps(manifest,indent=2)+"\n"
        (case/"manifest.json").write_text(payload)
        save(case/"source.json",dict(load(base/"source.json"),manifest_sha256=sha256(payload.encode()).hexdigest(),
                                    training_arm=name,matched_transcripts=receipt["matched_count"]))
    print("Prepared base, additional-human, and human-plus-stock manifests",flush=True)


def compare(baseline,human,mixed,datasets,out):
    paths = dict(baseline=baseline,human=human,mixed=mixed)
    results = {key:load(path/"scores.json")["metrics"]["matching"] for key,path in paths.items()}
    evidence = {key:{(r["split"],r["uid"]):r for r in load(path/"transcripts.json")
                     if r["mode"]=="matching"} for key,path in paths.items()}
    if not (set(evidence["baseline"])==set(evidence["human"])==set(evidence["mixed"])):
        raise ValueError("Training arms do not share all evaluation waveforms")
    duration = {}
    for arm in ("base","human","mixed"):
        items = [r for r in load(datasets/arm/"manifest.json") if r["split"]=="train"]
        duration[arm] = dict(clips=len(items),seconds=float(sum(r["duration_seconds"] for r in items)))
    rng = np.random.default_rng(SEED)
    paired = {}
    for ref,alt in (("baseline","human"),("baseline","mixed"),("human","mixed")):
        paired[ref+"_"+alt] = {}
        for split in sorted(results[ref]):
            keys = [k for k in sorted(evidence[ref]) if k[0]==split]
            differences = np.asarray([evidence[alt][k]["word_errors"]-evidence[ref][k]["word_errors"] for k in keys])
            words = np.asarray([evidence[ref][k]["words"] for k in keys])
            draws = rng.integers(0,len(keys),size=(2048,len(keys)))
            sample_gaps = 100*differences[draws].sum(axis=1)/words[draws].sum(axis=1)
            paired[ref+"_"+alt][split] = dict(cases=len(keys),word_error_delta=int(differences.sum()),
                 improved=int((differences<0).sum()),worsened=int((differences>0).sum()),
                 sentence_bootstrap_delta_wer_pp=np.quantile(sample_gaps,[.025,.975]).tolist())
    out.mkdir(parents=True,exist_ok=False)
    save(out/"scores.json",dict(arms=results,paired=paired,training_budgets=duration,
         intervals_note="Resamples utterances, so these intervals are descriptive and do not represent "
                        "uncertainty over speakers. The arms use the same additions by transcript."))
    print({arm:{split:(row["word_errors"],row["focus_correct"]) for split,row in score.items()}
           for arm,score in results.items()},flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    stages=parser.add_subparsers(dest="stage",required=True)
    select=stages.add_parser("prepare")
    for field in ("base","lj","other","out"):
        select.add_argument(field,type=Path)
    select.add_argument("--count",type=int,default=192)
    encode=stages.add_parser("extract")
    for field in ("base","capture","out"):
        encode.add_argument(field,type=Path)
    encode.add_argument("--device",choices=("cpu","mps"),default="mps")
    report=stages.add_parser("compare")
    for field in ("baseline","human","mixed","datasets","out"):
        report.add_argument(field,type=Path)
    args=parser.parse_args()
    if args.stage=="prepare":
        prepare(args.base,args.lj,args.other,args.out,args.count)
    elif args.stage=="extract":
        extract(args.base,args.capture,args.out,args.device)
    else:
        compare(args.baseline,args.human,args.mixed,args.datasets,args.out)
