"""Prepare text-matched human and synthetic donor clips without touching held-out words."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from media_library import unified_speech_say_timing as timing
from media_library.unified_speech_strategy import capture_reference,load,save
from media_library.unified_speech_word_repair import RATE,tokenise

from .boundary_training_plan import source_wave

ROOT=Path("artifacts/resonance")
HUMAN=Path("artifacts/source_filter/corpus-scale-1")
STOCK="Ava (Premium)"
SEED=80356


def run(out):
    out.mkdir(parents=True,exist_ok=False)
    synthetic=out/"stock"
    synthetic.mkdir()
    donor=load(ROOT/"teacher-boundaries-1/donor-audit.json")
    accepted=set(donor["accepted"])
    exclude=set(donor["held"])|set(load(ROOT/"prospective-plan-1/extra-pronunciations.json"))
    pool=[]
    frequencies=Counter()
    for row in load(HUMAN/"manifest.json"):
        words=tokenise(row["text"])
        known=set(words)&accepted
        if row["split"]=="train" and known and not (set(words)&exclude):
            pool.append((row,known))
            frequencies.update(known)
    rng=np.random.default_rng(SEED)
    rng.shuffle(pool)
    pool.sort(key=lambda x:-sum(min(.9,1/np.sqrt(frequencies[w])) for w in x[1]))
    selected=[row for row,_ in pool[:72]]
    save(out/"selected-utterances.json",selected)

    def capture(row):
        path=synthetic/f"{row['id']}.wav"
        capture_reference(dict(row,voice=STOCK),path)
        return path

    with ThreadPoolExecutor(max_workers=4) as pool:
        files=list(pool.map(capture,selected))
    aligner=timing.Aligner()
    records=[]
    sources=[]
    counts=Counter()
    for i,(row,stock) in enumerate(zip(selected,files,strict=True),1):
        human=HUMAN/"recordings"/f"{row['id']}.wav"
        words=tokenise(row["text"])
        grouped={}
        for label,path in (("human",human),("stock",stock)):
            wave=source_wave(path)
            spans=timing.timeline(wave,aligner.boundaries(path,words))
            grouped[label]=dict(path=str(path),spans=spans)
        sources.append(dict(uid=row["id"],text=row["text"],sides=grouped))
        for index,word in enumerate(words):
            if word not in accepted or counts[word]>=18:
                continue
            intervals={name:side["spans"][index] for name,side in grouped.items()}
            if any(b-a<round(.035*RATE) for a,b in intervals.values()):
                continue
            records.append(dict(uid=row["id"],word=word,position=index,intervals=intervals))
            counts[word]+=1
        if i%18==0:
            print(i,"matched human and stock utterances aligned",flush=True)
    save(out/"paired-index.json",records)
    save(out/"paired-source.json",sources)
    save(out/"protocol.json",dict(corpus="LJ Speech 1.1",reader="Linda Johnson",stock_voice=STOCK,
        clip_pairs=len(selected),matched_words=len(records),word_counts=dict(sorted(counts.items())),
        excluded_words=sorted(exclude),seed=SEED,
        selection="Prefer sentences containing less represented accepted words. Maximum 18 aligned occurrences per word.",
        constraint="Same transcript and word position in both source recordings. Both arms retain only positions "
                   "that align to a plausible length in both recordings.",
        credits="Linda Johnson and LibriVox recordings, Keith Ito annotations. https://keithito.com/LJ-Speech-Dataset/"))
    evaluate_native(out,aligner,accepted|set(donor["held"]))


def evaluate_native(out,aligner,vocabulary):
    lodore=Path("artifacts/source_filter/linda-lodore")
    cohorts={"lj-test":[dict(row,path=str(HUMAN/"recordings"/f"{row['id']}.wav"))
                         for row in load(HUMAN/"manifest.json") if row["split"]=="test"],
             "lodore-test":[dict(row,id=Path(row["clip"]).stem,path=str(lodore/"clips"/row["clip"]))
                            for row in load(lodore/"manifest.json") if row["split"]=="test"]}
    result=[]
    for cohort,rows in cohorts.items():
        counts=Counter()
        for row in rows[:20]:
            path=Path(row["path"])
            words=tokenise(row["text"])
            if not set(words)&vocabulary:
                continue
            wave=source_wave(path)
            spans=timing.timeline(wave,aligner.boundaries(path,words))
            for i,(word,(a,b)) in enumerate(zip(words,spans,strict=True)):
                if word in vocabulary and counts[word]<4 and b-a>=round(.045*RATE):
                    result.append(dict(uid=f"{cohort}-{row['id']}-{i}",word=word,path=str(path),interval=[a,b],cohort=cohort))
                    counts[word]+=1
    save(out/"native-evaluation.json",result)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    run(parser.parse_args().out)
