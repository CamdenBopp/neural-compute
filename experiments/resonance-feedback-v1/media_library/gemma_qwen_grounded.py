"""Tune Qwen on aligned audio segments with a matched versus swapped loss."""
import argparse
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten
import numpy as np

from .gemma_qwen_aligned import aligned, evaluate, normalize, prefix
from .gemma_qwen_train import DEFAULT_BASE, load_model, read, save

SEED=236


class GroundedQwen(nn.Module):
    def __init__(self,attachment,bridge):
        super().__init__()
        self.qwen=attachment
        self.bridge=bridge
        self.bridge.freeze()
        self.qwen.projector.freeze()
        self.qwen.add_lora()
        self.scale=(attachment.decoder.args.hidden_size**.5)*attachment.embedding_rms

    def transcription_loss(self,speech,labels):
        projected = normalize(self.bridge(speech))*self.scale
        context = prefix(self.qwen,projected)
        tail = self.qwen.decoder.model.embed_tokens(labels[:-1])[None]
        embeds = mx.concatenate((context,tail),axis=1)
        hidden = self.qwen.decoder.model(None,input_embeddings=embeds)[:,-len(labels):,:]
        logits = self.qwen.head(hidden)[0].astype(mx.float32)
        return nn.losses.cross_entropy(logits,labels,reduction="mean")


def prepared(model,records,split):
    chosen=[row for row in records if row["split"]==split]
    inputs,_=aligned(model,chosen,False)
    candidates=[(row,x,mx.array(model.tokenizer.encode(row["reference"],add_special_tokens=False)+
                [model.tokenizer.eos_token_id])) for row,x,_ in inputs if len(x)]
    result=[]
    for row,x,y in candidates:
        other = min((item for item in candidates if item[0]["reference"]!=row["reference"]),
                    key=lambda item:abs(len(item[1])-len(x)))
        donor = other[1]
        warped=donor[mx.array(np.rint(np.linspace(0,len(donor)-1,len(x))).astype(np.int32))]
        result.append((x,warped,y))
    return result


def measured(model,examples):
    trials=[]
    for real,wrong,transcript in examples:
        p=model.transcription_loss(real,transcript)
        n=model.transcription_loss(wrong,transcript)
        mx.eval(p,n)
        trials.append((p.item(),n.item()))
    values=np.asarray(trials)
    return dict(pairs=len(trials),matched_loss=float(values[:,0].mean()),
                swapped_loss=float(values[:,1].mean()),
                matched_preferred=int((values[:,0]<values[:,1]).sum()))


def optimize(model,train,validation,out,steps):
    unseen=[key for key,_ in tree_flatten(model.trainable_parameters()) if ".lora_" not in key]
    if unseen:
        raise ValueError(f"Unexpected trainable keys {unseen}")
    initial=measured(model,validation)
    best=initial["matched_loss"]
    mx.save_safetensors(str(out/"grounded-lora.safetensors"),dict(tree_flatten(model.trainable_parameters())))
    print("Initial grounding validation",initial,flush=True)
    random=np.random.default_rng(SEED)
    history=[]
    optimizer=optim.AdamW(learning_rate=.00028)

    def objective(current,real,wrong,expected,use_contrast):
        positive=current.transcription_loss(real,expected)
        if not use_contrast:
            return positive
        negative=current.transcription_loss(wrong,expected)
        return positive+.25*nn.softplus(.5+positive-negative)

    gradients=nn.value_and_grad(model,objective)
    order=np.empty(0,dtype=np.int32)
    for end in range(1,steps+1):
        if not len(order):
            order=random.permutation(len(train))
        chosen,order=order[0],order[1:]
        loss,grads=gradients(model,*train[chosen],end%2==0)
        optimizer.update(model,grads)
        mx.eval(loss,model.trainable_parameters(),optimizer.state)
        if not np.isfinite(loss.item()):
            raise RuntimeError(f"Nonfinite training loss at step {end}")
        if end%24==0 or end==steps:
            stats=measured(model,validation)
            print(end,stats,flush=True)
            history.append(dict(step=end,**stats))
            if stats["matched_loss"]<best:
                best=stats["matched_loss"]
                mx.save_safetensors(str(out/"grounded-lora.safetensors"),dict(tree_flatten(model.trainable_parameters())))
            save(out/"training.json",dict(seed=SEED,steps=steps,training_cases=len(train),
                 initial=initial,measurements=history,selection="Minimum validation loss on matched audio."))
    model.load_weights(str(out/"grounded-lora.safetensors"),strict=False)


def setup(spans,pretrained,base):
    rows=[read(spans)] if spans.is_file() else read(spans/"spans.json")
    attachment=load_model(base)
    terms=np.asarray(read(pretrained/"training.json")["token_vocabulary"])
    table=normalize(attachment.decoder.model.embed_tokens(mx.array(terms)).astype(mx.float32))
    location=pretrained/"aligned-bridge.safetensors"
    dims=mx.load(str(location))["layers.0.weight"].size
    bridge=nn.Sequential(nn.LayerNorm(dims),nn.Linear(dims,table.shape[1]))
    bridge.load_weights(str(location))
    tuned=GroundedQwen(attachment,bridge)
    return rows,attachment,bridge,tuned,table,terms


def run(spans,pretrained,base,out,steps):
    rows,attachment,bridge,tuned,table,terms=setup(spans,pretrained,base)
    train=prepared(attachment,rows,"train")
    validation=prepared(attachment,rows,"validation")[:12]
    out.mkdir(parents=True,exist_ok=False)
    optimize(tuned,train,validation,out,steps)
    evaluate(attachment,bridge,table,terms,rows,out,42,True)


def probe(spans,pretrained,base,trained,out):
    rows,attachment,_,tuned,_,_=setup(spans,pretrained,base)
    held={split:prepared(attachment,rows,split) for split in ("test","test-stock","test-external")}
    result={"unaltered_qwen":{split:measured(tuned,items) for split,items in held.items()}}
    tuned.load_weights(str(trained/"grounded-lora.safetensors"),strict=False)
    result["grounded_qwen"]={split:measured(tuned,items) for split,items in held.items()}
    out.mkdir(parents=True,exist_ok=False)
    save(out/"audio-probe.json",result)
    print(result,flush=True)


def predict_file(spans,pretrained,base,weights,max_tokens):
    rows,attachment,bridge,tuned,_,_=setup(spans,pretrained,base)
    tuned.load_weights(str(weights/"grounded-lora.safetensors"),strict=False)
    candidates,_=aligned(attachment,rows,False)
    _,frames,_=candidates[0]
    if not len(frames):
        print("")
        return
    input_sequence=prefix(attachment,normalize(bridge(frames))*tuned.scale)
    print(attachment.answer_embeddings(input_sequence,max_tokens))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("spans","pretrained","out"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--base",type=Path,default=DEFAULT_BASE)
    parser.add_argument("--steps",type=int,default=96)
    parser.add_argument("--probe-trained",type=Path)
    parser.add_argument("--predict",action="store_true")
    parser.add_argument("--max-tokens",type=int,default=42)
    args=parser.parse_args()
    mx.random.seed(SEED)
    if args.predict:
        predict_file(args.spans,args.pretrained,args.base,args.out,args.max_tokens)
    elif args.probe_trained is not None:
        probe(args.spans,args.pretrained,args.base,args.probe_trained,args.out)
    else:
        run(args.spans,args.pretrained,args.base,args.out,args.steps)
