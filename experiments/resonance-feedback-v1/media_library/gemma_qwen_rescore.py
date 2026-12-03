"""Rerank acoustic hypotheses with our Qwen, with and without audio conditioning."""
import argparse
from pathlib import Path

import mlx.core as mx
from mlx_lm.models.cache import KVCache, make_prompt_cache
import numpy as np

from .gemma_qwen_train import DEFAULT_BASE, load_model, read, save

WEIGHTS = (0.,.125,.25,.5,1.)
MODES = ("text_prior","joint_audio","joint_zero","audio_difference")


def tokens(model,row):
    eos = model.tokenizer.eos_token_id
    sequences = [model.tokenizer.encode(c["text"],add_special_tokens=False)+[eos]
                 for c in row["candidates"]]
    length = max(map(len,sequences))
    padded = [seq+[eos]*(length-len(seq)) for seq in sequences]
    return mx.array(padded),np.asarray([len(a) for a in sequences])


def scores_cached(model,token_ids,lengths,audio=None):
    empty = mx.array([],dtype=mx.int32)
    if audio is None:
        prefix = mx.concatenate((model._front,model._tail))
        embeds = model.decoder.model.embed_tokens(prefix)[None]
    else:
        embeds = model.embeddings(audio,empty)
    prefix_cache = make_prompt_cache(model.decoder)
    prefix_states = model.decoder.model(None,cache=prefix_cache,input_embeddings=embeds)
    logits = model.head(prefix_states[:,-1,:]).astype(mx.float32)[0]
    first = logits-mx.logsumexp(logits)
    width = token_ids.shape[1]
    output = []
    for start in range(0,len(lengths),3):
        selected = token_ids[start:start+3]
        values = first[selected[:,0]][:,None]
        if width>1:
            cache = []
            for original in prefix_cache:
                keys,vals,offset = original.state
                copy = KVCache()
                copy.state = (mx.repeat(keys,len(selected),axis=0),mx.repeat(vals,len(selected),axis=0),offset)
                cache.append(copy)
            states = model.decoder.model(selected[:,:-1],cache=cache)
            logits = model.head(states).astype(mx.float32)
            log_probs = logits-mx.logsumexp(logits,axis=-1,keepdims=True)
            tail = mx.take_along_axis(log_probs,selected[:,1:,None],axis=-1)[...,0]
            values = mx.concatenate((values,tail),axis=1)
        scored = np.asarray(values)
        output.extend(float(np.sum(row[:n])) for row,n in zip(scored,lengths[start:start+3],strict=True))
    return np.asarray(output)*float(np.median(lengths))/lengths


def scores(model,token_ids,lengths,audio=None):
    prefix = mx.concatenate((model._front,model._tail))
    width = token_ids.shape[1]
    output = []
    for start in range(0,len(lengths),3):
        selected = token_ids[start:start+3]
        if audio is None:
            embedded = [model.decoder.model.embed_tokens(mx.concatenate((prefix,seq[:-1])))[None]
                        for seq in selected]
        else:
            embedded = [model.embeddings(audio,seq[:-1]) for seq in selected]
        states = model.decoder.model(None,input_embeddings=mx.concatenate(embedded,axis=0))[:,-width:,:]
        logits = model.head(states).astype(mx.float32)
        log_probs = logits-mx.logsumexp(logits,axis=-1,keepdims=True)
        values = np.asarray(mx.take_along_axis(log_probs,selected[...,None],axis=-1)[...,0])
        output.extend(float(np.sum(row[:n])) for row,n in zip(values,lengths[start:start+3],strict=True))
    return np.asarray(output)*float(np.median(lengths))/lengths


def compare(rows,mode,strength,split):
    cohort = [r for r in rows if r["split"]==split]
    picks = []
    for row in cohort:
        choices = row["candidates"]
        index = max(range(len(choices)),key=lambda i:choices[i]["acoustic_score"]+strength*choices[i][mode])
        picks.append(index)
    errors = sum(r["candidates"][i]["word_errors"] for r,i in zip(cohort,picks,strict=True))
    words = sum(r["words"] for r in cohort)
    baseline = sum(r["candidates"][0]["word_errors"] for r in cohort)
    return dict(cases=len(cohort),words=words,errors=errors,wer=errors/words,
                baseline_errors=baseline,changes=sum(i!=0 for i in picks),strength=strength,
                chosen=[dict(uid=r["uid"],candidate=r["candidates"][i]["text"],
                             reference=r["target"],word_errors=r["candidates"][i]["word_errors"])
                        for r,i in zip(cohort,picks,strict=True)])


def run(features,lattice,adapter,base,out,cached=False):
    rows = read(lattice/"lattice.json")
    bank = {r["id"]:r for r in read(features/"manifest.json")}
    model = load_model(base)
    score_batch = scores_cached if cached else scores
    out.mkdir(parents=True,exist_ok=False)
    for i,row in enumerate(rows,1):
        ids,lengths = tokens(model,row)
        text = score_batch(model,ids,lengths)
        for candidate,value in zip(row["candidates"],text,strict=True):
            candidate["text_prior"] = float(value)
        if i%12==0:
            print(i,"/",len(rows),"text priors",flush=True)
    model.add_lora()
    model.load_weights(str(adapter/"joint.safetensors"),strict=False)
    for i,row in enumerate(rows,1):
        ids,lengths = tokens(model,row)
        speech = mx.array(np.load(bank[row["uid"]]["features"],allow_pickle=False))
        actual = score_batch(model,ids,lengths,speech)
        null = score_batch(model,ids,lengths,mx.zeros_like(speech))
        for candidate,a,b in zip(row["candidates"],actual,null,strict=True):
            candidate.update(joint_audio=float(a),joint_zero=float(b),audio_difference=float(a-b))
        if i%12==0:
            print(i,"/",len(rows),"audio and null scores",flush=True)
    save(out/"scored-candidates.json",rows)
    selected = {}
    for mode in MODES:
        validate = [compare(rows,mode,w,"validation") for w in WEIGHTS]
        best = min(validate,key=lambda item:(item["errors"],item["strength"]))
        strength = best["strength"]
        selected[mode] = dict(fitted_strength=strength,
            validation_search=[dict(strength=r["strength"],errors=r["errors"]) for r in validate],
            test=compare(rows,mode,strength,"test"),
            stock=compare(rows,mode,strength,"test-stock"))
    save(out/"scores.json",selected)
    print({mode:{key:group[key]["errors"] for key in ("test","stock")}|
                {"strength":group["fitted_strength"]} for mode,group in selected.items()},flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("features","lattice","adapter","out"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--base",type=Path,default=DEFAULT_BASE)
    parser.add_argument("--cached",action="store_true")
    args=parser.parse_args()
    run(args.features,args.lattice,args.adapter,args.base,args.out,args.cached)
