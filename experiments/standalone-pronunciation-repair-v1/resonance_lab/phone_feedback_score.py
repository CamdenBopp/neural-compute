"""Score generated consonants with a frozen independent phonetic CTC checkpoint."""
import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read
from scipy.signal import resample_poly
import torch
from transformers import Wav2Vec2FeatureExtractor,Wav2Vec2ForCTC

from media_library.unified_speech_strategy import load,save

MODEL="facebook/wav2vec2-lv-60-espeak-cv-ft"
REVISION="ae45363bf3413b374fecd9dc8bc1df0e24c3b7f4"
PHONES={"p":"p","t":"t","k":"k","s":"s","S":"ʃ","f":"f","m":"m","n":"n"}


@torch.inference_mode()
def run(folder):
    torch.set_num_threads(4)
    device="mps" if torch.backends.mps.is_available() else "cpu"
    extractor=Wav2Vec2FeatureExtractor.from_pretrained(MODEL,revision=REVISION,local_files_only=True)
    model=Wav2Vec2ForCTC.from_pretrained(MODEL,revision=REVISION,local_files_only=True).eval().to(device)
    from huggingface_hub import hf_hub_download
    vocabulary=load(Path(hf_hub_download(MODEL,"vocab.json",revision=REVISION,local_files_only=True)))
    ids=[vocabulary[p] for p in PHONES.values()]
    names=list(PHONES)
    reverse={index:phone for phone,index in vocabulary.items()}
    rows=load(folder/"audio.json")
    calibration=folder/"native-calibration.json"
    if calibration.is_file():
        rows+=load(calibration)
    tests=[(row,arm,file) for row in rows for arm,file in row["files"].items()]
    result=[]
    for first in range(0,len(tests),8):
        batch=tests[first:first+8]
        signals=[]
        for _,_,file in batch:
            rate,pcm=read(file)
            from math import gcd
            divisor=gcd(rate,16000)
            signals.append(resample_poly(pcm.astype(np.float32)/32768,16000//divisor,rate//divisor))
        prepared=extractor(signals,sampling_rate=16000,return_tensors="pt",padding=True)
        try:
            logits=model(**{key:value.to(device) for key,value in prepared.items()}).logits.cpu()
        except RuntimeError:
            if device=="cpu":
                raise
            device="cpu"
            model.to(device)
            logits=model(**prepared).logits.cpu()
        posteriors=logits.softmax(dim=-1).sum(dim=1).numpy()
        for (row,arm,_),scores in zip(batch,posteriors,strict=True):
            allowed=scores[ids]
            order=np.argsort(allowed)[::-1]
            expected,wrong=row["expected"],row["wrong"]
            rank=names[int(order[0])]
            unbounded=scores.copy()
            unbounded[vocabulary["<pad>"]]=0
            result.append(dict(uid=row["uid"],arm=arm,expected=expected,wrong=wrong,chosen=rank,
                       full_vocabulary_top=reverse[int(np.argmax(unbounded))],
                       correct=rank==expected,full_vocabulary_correct=reverse[int(np.argmax(unbounded))]==PHONES[expected],
                       intended_beats_planted=bool(allowed[names.index(expected)]>allowed[names.index(wrong)]),
                       ranked_consonants=[(names[int(i)],float(allowed[i]/allowed.sum())) for i in order[:3]]))
    save(folder/"independent-phoneme-grades.json",result)
    summary={}
    for arm in sorted({r["arm"] for r in result}):
        selected=[r for r in result if r["arm"]==arm]
        summary[arm]=dict(cases=len(selected),**{key:sum(r[key] for r in selected)
                                              for key in ("correct","full_vocabulary_correct","intended_beats_planted")})
    save(folder/"independent-phoneme-scores.json",dict(model=MODEL,revision=REVISION,results=summary,
         scope="Fixed-duration consonant slices. Scores are acoustic CTC mass rankings, not sentence phone error. "
               "No intended transcript or route decisions enter the external network."))
    print(summary,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    run(parser.parse_args().out)
