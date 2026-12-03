"""Compute phonetic likelihood ratios for matched complete-word contrasts."""
import argparse
from collections import defaultdict
from math import gcd
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read
from scipy.signal import resample_poly
import torch
from torch.nn.functional import ctc_loss
from transformers import Wav2Vec2FeatureExtractor,Wav2Vec2ForCTC
from huggingface_hub import hf_hub_download

from media_library.unified_speech_strategy import load,save
from .phone_feedback_score import MODEL,REVISION


def scores(log_prob,length,hypotheses,blank):
    inputs=log_prob[:length,None,:].repeat(1,len(hypotheses),1)
    target=torch.tensor([phone for sequence in hypotheses for phone in sequence],dtype=torch.long)
    costs=ctc_loss(inputs,target,torch.full((len(hypotheses),),length),
                   torch.tensor([len(sequence) for sequence in hypotheses]),blank=blank,reduction="none")
    return -costs.numpy()


@torch.inference_mode()
def run(plan,renders,out,native_only=False,reuse=None,old_renders=None,synthetic_only=False,match_arm=None,
        exact_lengths=False,audit_outputs=False,candidate_lexicon=None):
    out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(4)
    device="mps" if torch.backends.mps.is_available() else "cpu"
    extractor=Wav2Vec2FeatureExtractor.from_pretrained(MODEL,revision=REVISION,local_files_only=True)
    model=Wav2Vec2ForCTC.from_pretrained(MODEL,revision=REVISION,local_files_only=True).eval().to(device)
    codebook=load(Path(hf_hub_download(MODEL,"vocab.json",revision=REVISION,local_files_only=True)))
    symbols={code:phone for phone,code in codebook.items()}
    blank=model.config.pad_token_id
    candidate_names=[]
    candidate_ids=[]
    if candidate_lexicon is not None:
        for word,pronunciations in candidate_lexicon.items():
            for pronunciation in pronunciations:
                candidate_names.append(word)
                candidate_ids.append([codebook[phone] for phone in pronunciation])
    cache=out/"native-grades.json"
    if native_only:
        rows=load(plan/"native-audio.json")
    else:
        rows=[] if cache.is_file() or synthetic_only else load(plan/"native-audio.json")
        rows+=load(renders/"audio.json")
    saved={}
    if reuse is not None:
        previous=load(plan/"native-audio.json")+load(old_renders/"audio.json")
        locations={(r["uid"],arm):file for r in previous for arm,file in r["files"].items()}
        saved={(g["uid"],g["arm"],locations[g["uid"],g["arm"]],g["expected"],g["competitor"]):g
               for g in load(reuse/"grades.json")}
    files=[]
    result=[]
    for row in rows:
        for arm,file in row["files"].items():
            old=saved.get((row["uid"],arm,file,row["word"],row["alternate"]))
            if old is None:
                files.append((row,arm,file))
            else:
                result.append(old)
    def waveform(path):
        rate,pcm=read(path)
        d=gcd(rate,16000)
        return resample_poly(pcm.astype(np.float32)/32768,16000//d,rate//d)

    if exact_lengths:
        buckets=defaultdict(list)
        for row in files:
            wave=waveform(row[2])
            buckets[len(wave)].append((row,wave))
        batches=((tuple(row for row,_ in bucket[i:i+8]),tuple(wave for _,wave in bucket[i:i+8]))
                 for bucket in buckets.values() for i in range(0,len(bucket),8))
    else:
        plain=(files[i:i+8] for i in range(0,len(files),8))
        batches=((batch,tuple(waveform(path) for _,_,path in batch)) for batch in plain)
    completed=0
    for batch,waves in batches:
        inputs=extractor(list(waves),sampling_rate=16000,return_tensors="pt",padding=True,return_attention_mask=True)
        try:
            output=model(**{key:value.to(device) for key,value in inputs.items()}).logits.cpu()
        except RuntimeError:
            if device=="cpu":
                raise
            device="cpu"
            model.to(device)
            output=model(**inputs).logits.cpu()
        log_prob=output.log_softmax(dim=-1)
        lengths=model._get_feat_extract_output_lengths(inputs["attention_mask"].sum(dim=-1)).tolist()
        for i,(row,arm,_) in enumerate(batch):
            prefixes=row["prefix_options"]
            hypotheses=[[codebook[p] for p in prefix+row[key]]
                        for key in ("expected","competitor") for prefix in prefixes]
            likelihood=scores(log_prob[i],lengths[i],hypotheses,blank)
            a=float(np.max(likelihood[:len(prefixes)]))
            b=float(np.max(likelihood[len(prefixes):]))
            gap=a-b
            result.append(dict(uid=row["uid"],pair_id=row["pair_id"],voice_index=row["voice_index"],
                               arm=arm,expected=row["word"],competitor=row["alternate"],
                               expected_loglik=a,competitor_loglik=b,margin=gap,correct=gap>0))
            if audit_outputs:
                decoded=torch.unique_consecutive(log_prob[i,:lengths[i]].argmax(-1)).tolist()
                result[-1].update(blank_loglik=float(log_prob[i,:lengths[i],blank].sum()),
                                  greedy_phones=[symbols[token] for token in decoded if token!=blank])
            if candidate_ids:
                all_scores=scores(log_prob[i],lengths[i],candidate_ids,blank)
                lexical={}
                for word,value in zip(candidate_names,all_scores,strict=True):
                    lexical[word]=max(lexical.get(word,-np.inf),float(value))
                result[-1]["lexical_loglik"]=lexical
        previous=completed
        completed+=len(batch)
        if completed//64 > previous//64 or completed==len(files):
            print(completed,"/",len(files),"contrast files scored",flush=True)
    if native_only:
        save(cache,result)
        print(sum(row["correct"] for row in result),"/",len(result),"native contrasts",flush=True)
        return
    if cache.is_file():
        result=load(cache)+result
    save(out/"grades.json",result)
    summary=defaultdict(list)
    for row in result:
        summary[row["arm"]].append(row)
    if match_arm is None:
        match_arm="context-listening" if "context-listening" in summary else "closed-loop"
    matched={r["uid"] for r in summary[match_arm]}
    def table(records,subset):
        rows=[r for r in records if subset is None or r["uid"] in subset]
        return dict(cases=len(rows),correct=sum(r["correct"] for r in rows),
                    median_margin=float(np.median([r["margin"] for r in rows])) if rows else None)
    by_arm={arm:table(records,None) for arm,records in summary.items()}
    same_cases={arm:table(records,matched) for arm,records in summary.items()}
    save(out/"scores.json",dict(model=MODEL,revision=REVISION,all_cases=by_arm,repair_matched=same_cases,
                                note="Positive log-likelihood margin favors the intended pronunciation. "
                                     "Two shared prefix pronunciations are allowed identically for each word option. "
                                     "This is an acoustic forced-choice score, not open-transcript phone accuracy."))
    print(by_arm,same_cases,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("renders",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--native-only",action="store_true")
    parser.add_argument("--synthetic-only",action="store_true")
    parser.add_argument("--reuse",type=Path)
    parser.add_argument("--old-renders",type=Path)
    parser.add_argument("--match-arm")
    parser.add_argument("--exact-lengths",action="store_true")
    args=parser.parse_args()
    if (args.reuse is None)!=(args.old_renders is None):
        parser.error("Provide both previous scores and previous render manifest for reuse")
    if args.native_only and args.synthetic_only:
        parser.error("Choose one source filter")
    run(args.plan,args.renders,args.out,args.native_only,args.reuse,args.old_renders,args.synthetic_only,args.match_arm,
        args.exact_lengths)
