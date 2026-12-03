"""Train a span-aligned bridge from Gemma hidden states to Qwen token embeddings."""
import argparse
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from .gemma_qwen_train import DEFAULT_BASE, error_count, load_model, read, save, tokens

SEED = 1818
METHODS = ("ctc","nearest_qwen_token","aligned_qwen","wrong_audio_qwen","qwen_copy_ctc")


def normalize(array):
    return array*mx.rsqrt(mx.maximum(mx.sum(array**2,axis=-1,keepdims=True),1e-10))


def acoustic_tokens(tokenizer,features,text,spans):
    if not text:
        return np.empty((0,features.shape[1]*2),dtype=np.float32),[]
    encoded = tokenizer._tokenizer(text,add_special_tokens=False,return_offsets_mapping=True)
    ids = []
    values = []
    for identity,(a,b) in zip(encoded["input_ids"],encoded["offset_mapping"],strict=True):
        if not 0<=a<b<=len(spans):
            raise ValueError(f"Unexpected token offsets for {text!r}: {(a,b)}")
        first,last = spans[a][0],spans[b-1][1]
        part = features[first:last]
        if len(part)==0:
            raise ValueError("Alignment generated an empty acoustic segment")
        center = features[(first+last-1)//2]
        values.append(np.concatenate((np.mean(part,axis=0),center)))
        ids.append(identity)
    return np.asarray(values,dtype=np.float32),ids


def aligned(model,items,use_reference):
    matrices,identities = [],[]
    for record in items:
        features = np.load(record["features"],allow_pickle=False).astype(np.float32)
        if use_reference:
            if "reference_spans" not in record:
                continue
            text,spans = record["reference"],record["reference_spans"]
        else:
            text,spans = record["greedy"],record["greedy_spans"]
        values,ids = acoustic_tokens(model.tokenizer,features,text,spans)
        matrices.append((record,mx.array(values),ids))
        identities.extend(ids)
    return matrices,sorted(set(identities))


def token_loss(bridge,x,y,table):
    observed = normalize(bridge(x))
    expected = table[y]
    margin = observed @ table.T
    return nn.losses.cross_entropy(margin*17,y,reduction="mean") + .30*mx.mean(1-mx.sum(observed*expected,axis=-1))


def retrieval(bridge,features,labels,table):
    scores = normalize(bridge(features)) @ table.T
    guesses = np.asarray(mx.argmax(scores,axis=-1))
    return float(np.mean(guesses==labels))


def pack(rows,index):
    features = mx.concatenate([bits for _,bits,_ in rows],axis=0)
    labels = np.asarray([index.get(i,-1) for _,_,ids in rows for i in ids],dtype=np.int32)
    return features,labels


def train(model,source,out,steps):
    records = read(source/"spans.json")
    train_items,terms = aligned(model,[r for r in records if r["split"]=="train"],True)
    dev_items,_ = aligned(model,[r for r in records if r["split"]=="validation"],True)
    mapping={key:i for i,key in enumerate(terms)}
    train_x,train_y = pack(train_items,mapping)
    dev_x,dev_y=pack(dev_items,mapping)
    relevant=np.flatnonzero(dev_y>=0)
    dev_coverage=len(relevant)/len(dev_y)
    dev_x=dev_x[mx.array(relevant.astype(np.int32))]
    dev_y=dev_y[relevant]
    token_embeddings=model.decoder.model.embed_tokens(mx.array(terms)).astype(mx.float32)
    table = normalize(token_embeddings)
    bridge=nn.Sequential(nn.LayerNorm(train_x.shape[-1]),nn.Linear(train_x.shape[-1],table.shape[-1]))
    loss=nn.value_and_grad(bridge,token_loss)
    optimizer=optim.AdamW(learning_rate=.0007,weight_decay=.02)
    random=np.random.default_rng(SEED)
    trace=[]
    best=-1.
    weights=out/"aligned-bridge.safetensors"
    for step in range(1,steps+1):
        batch=random.integers(0,len(train_y),size=64,dtype=np.int32)
        metric,grad=loss(bridge,train_x[mx.array(batch)],mx.array(train_y[batch]),table)
        optimizer.update(bridge,grad)
        mx.eval(metric,bridge.parameters(),optimizer.state)
        if step==1 or step%80==0 or step==steps:
            correct=retrieval(bridge,dev_x,dev_y,table)
            trace.append(dict(step=step,train_loss=float(metric.item()),validation_token_top1=correct))
            if correct>best:
                best=correct
                bridge.save_weights(str(weights))
            print(f"step {step}: aligned-token validation top-1 {correct:.3f}",flush=True)
    save(out/"training.json",dict(seed=SEED,input_width=train_x.shape[-1],training_tokens=len(train_y),training_cases=len(train_items),
                                 validation_cases=len(dev_items),validation_vocab_coverage=dev_coverage,
                                 token_vocabulary=terms,trace=trace))
    bridge.load_weights(str(weights))
    return bridge, table, np.asarray(terms),records


def prefix(model,embeddings):
    before=model.decoder.model.embed_tokens(model._front)
    after=model.decoder.model.embed_tokens(model._tail)
    return mx.concatenate((before,embeddings.astype(before.dtype),after))[None]


def focus_scores(receipts):
    def before_above(words):
        return words[words.index("above")-1] if "above" in words and words.index("above")>0 else None

    result={}
    for method in METHODS:
        external=[r for r in receipts if r["method"]==method and r["split"]=="test-external"]
        stock=[r for r in receipts if r["method"]==method and r["split"]=="test-stock"]
        result[method]=dict(external_cases=len(external),stock_cases=len(stock),
           before_above_correct=sum(before_above(tokens(r["reference"])) is not None and
                                    before_above(tokens(r["text"]))==before_above(tokens(r["reference"]))
                                    for r in external),
           final_stock_word_correct=sum(r["final_word_correct"] for r in stock))
    return result


def evaluate(model,bridge,table,terms,records,out,max_tokens,full=False):
    all_held = [r for r in records if r["split"].startswith("test")]
    selected = [r for r in all_held if r["split"]=="test"]
    selected += [r for r in all_held if r["split"]=="test-stock"][:None if full else 12]
    selected += [r for r in all_held if r["split"]=="test-external"][::1 if full else 3]
    held,_=aligned(model,selected,False)
    receipts=[]
    for i,(row,features,ids) in enumerate(held):
        predicted=normalize(bridge(features)) if len(features) else mx.zeros((0,table.shape[1]))
        choices = [h for j,h in enumerate(held) if j!=i and h[0]["split"]==row["split"]
                   and h[0]["reference"]!=row["reference"] and len(h[1])]
        donor = min(choices,key=lambda h:abs(len(h[1])-len(features)))
        wrong=donor[1][mx.array(np.rint(np.linspace(0,len(donor[1])-1,len(features))).astype(np.int32))]
        norms=mx.sqrt(float(table.shape[1]))*model.embedding_rms
        mapped=predicted*norms
        shuffled=normalize(bridge(wrong))*norms if len(wrong) else mapped
        close=terms[np.asarray(mx.argmax(predicted@table.T,axis=-1))].tolist() if len(predicted) else []
        guessed={"ctc":row["greedy"],
                 "nearest_qwen_token":model.tokenizer.decode(close),
                 "aligned_qwen":model.answer_embeddings(prefix(model,mapped),max_tokens),
                 "wrong_audio_qwen":model.answer_embeddings(prefix(model,shuffled),max_tokens),
                 "qwen_copy_ctc":model.answer_embeddings(prefix(model,model.decoder.model.embed_tokens(
                     mx.array(ids,dtype=mx.int32))),max_tokens)}
        for method,text in guessed.items():
            reference=tokens(row["reference"])
            receipts.append(dict(uid=row["uid"],split=row["split"],method=method,reference=row["reference"],
                                 wrong_audio=donor[0]["uid"],
                                 text=text,words=len(reference),errors=error_count(reference,tokens(text)),
                                 final_word_correct=bool(reference and tokens(text)[-1:]==reference[-1:])))
        if (i+1)%11==0:
            print(i+1,"/",len(held),"utterances decoded",flush=True)
    metrics={}
    for method in METHODS:
        metrics[method]={}
        for split in sorted({r["split"] for r in receipts}):
            group=[r for r in receipts if r["method"]==method and r["split"]==split]
            words=sum(r["words"] for r in group)
            errors=sum(r["errors"] for r in group)
            metrics[method][split]=dict(clips=len(group),words=words,errors=errors,wer=errors/words,
                                        exact=sum(r["errors"]==0 for r in group),
                                        final_word_correct=sum(r["final_word_correct"] for r in group))
    save(out/"scores.json",metrics)
    save(out/"transcripts.json",receipts)
    save(out/"focus-scores.json",focus_scores(receipts))
    print({k:{split:info["errors"] for split,info in group.items()} for k,group in metrics.items()},flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spans",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--base",type=Path,default=DEFAULT_BASE)
    parser.add_argument("--steps",type=int,default=480)
    parser.add_argument("--max-tokens",type=int,default=42)
    parser.add_argument("--from-training",type=Path)
    parser.add_argument("--full",action="store_true")
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    mx.random.seed(SEED)
    model=load_model(args.base)
    if args.from_training:
        records=read(args.spans/"spans.json")
        report=read(args.from_training/"training.json")
        terms=np.asarray(report["token_vocabulary"])
        table=normalize(model.decoder.model.embed_tokens(mx.array(terms)).astype(mx.float32))
        weights=args.from_training/"aligned-bridge.safetensors"
        dimensions=mx.load(str(weights))["layers.0.weight"].size
        bridge=nn.Sequential(nn.LayerNorm(dimensions),nn.Linear(dimensions,table.shape[-1]))
        bridge.load_weights(str(weights))
        evaluate(model,bridge,table,terms,records,args.out,args.max_tokens,args.full)
    else:
        evaluate(model,*train(model,args.spans,args.out,args.steps),args.out,args.max_tokens,args.full)
