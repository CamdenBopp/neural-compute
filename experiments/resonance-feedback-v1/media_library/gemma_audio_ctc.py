"""Measure lexical alignment in frozen Gemma features with a small CTC readout."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import unicodedata

import numpy as np
import torch
from safetensors.torch import load_file, save_file
from torch import nn
from torch.nn.utils.rnn import pad_sequence

VOCABULARY = " abcdefghijklmnopqrstuvwxyz0123456789'"
LABELS = {letter:index+1 for index,letter in enumerate(VOCABULARY)}
SEED = 821


def dump(path,value):
    path.write_text(json.dumps(value,indent=2)+"\n")


def letters(text):
    text = unicodedata.normalize("NFKD",text.lower()).replace("’","'")
    return " ".join(re.sub("[^a-z0-9' ]"," ",text).split())


def distance(reference,candidate):
    costs = list(range(len(candidate)+1))
    for i,a in enumerate(reference,1):
        new = [i]
        for j,b in enumerate(candidate,1):
            new.append(min(new[-1]+1,costs[j]+1,costs[j-1]+int(a!=b)))
        costs = new
    return costs[-1]


class Readout(nn.Module):
    def __init__(self, dims):
        super().__init__()
        self.projection = nn.Sequential(nn.LayerNorm(dims),nn.Linear(dims,192),nn.GELU())
        self.context = nn.Conv1d(192,192,kernel_size=5,padding=2,groups=6)
        self.output = nn.Sequential(nn.LayerNorm(192),nn.Dropout(.12),nn.Linear(192,len(LABELS)+1))

    def forward(self, inputs):
        hidden = self.projection(inputs)
        linked = self.context(hidden.transpose(1,2)).transpose(1,2)
        return self.output(hidden+torch.nn.functional.gelu(linked))


def corpus(root):
    rows = json.loads((root/"manifest.json").read_text())
    for row in rows:
        x = torch.from_numpy(np.load(row["features"],allow_pickle=False).astype(np.float32))
        transcript = letters(row["text"])
        encoded = torch.tensor([LABELS[c] for c in transcript],dtype=torch.long)
        if len(encoded)==0:
            raise ValueError(f"Empty reference transcript: {row['id']}")
        minimum = len(encoded)+int((encoded[1:]==encoded[:-1]).sum())
        row.update(x=x,y=encoded,reference=transcript,feasible=len(x)>=minimum)
    return rows


def batches(rows,size,order=None):
    order = list(range(len(rows))) if order is None else order
    for start in range(0,len(order),size):
        selected = [rows[i] for i in order[start:start+size]]
        yield selected


def loss(model,rows,device):
    padded = pad_sequence([row["x"] for row in rows],batch_first=True).to(device)
    lengths = torch.tensor([len(row["x"]) for row in rows],dtype=torch.long)
    labels = torch.cat([row["y"] for row in rows])
    label_lengths = torch.tensor([len(row["y"]) for row in rows],dtype=torch.long)
    log_probs = model(padded).log_softmax(dim=-1).transpose(0,1).cpu()
    return nn.functional.ctc_loss(log_probs,labels,lengths,label_lengths,blank=0)


def collapse(tokens):
    output = []
    previous = 0
    for token in tokens:
        if token!=0 and token!=previous:
            output.append(VOCABULARY[token-1])
        previous = token
    return "".join(output).strip()


@torch.inference_mode()
def evaluate(model,rows,device,mode="matching"):
    model.eval()
    results = []
    for group in batches(rows,12):
        signals = []
        for row in group:
            x = row["x"]
            if mode=="reversed":
                x = x.flip(dims=(0,))
            elif mode=="zero":
                x = torch.zeros_like(x)
            elif mode=="wrong":
                choices = [r for r in rows if r["split"]==row["split"] and r["reference"]!=row["reference"]]
                donor = min(choices,key=lambda r:abs(len(r["x"])-len(x)))["x"]
                x = donor[torch.linspace(0,len(donor)-1,len(x)).round().long()]
            signals.append(x)
        ids = model(pad_sequence(signals,batch_first=True).to(device)).argmax(dim=-1).cpu().tolist()
        for row,encoded in zip(group,ids,strict=True):
            prediction = collapse(encoded[:len(row["x"])])
            target = row["reference"]
            receipt = dict(uid=row["id"],split=row["split"],mode=mode,reference=target,
                transcript=prediction,words=len(target.split()),characters=len(target),
                char_errors=distance(target,prediction),word_errors=distance(target.split(),prediction.split()))
            if row["split"]=="test-stock":
                receipt["focus_correct"] = prediction.split()[-1:]==target.split()[-1:]
            elif row.get("focus_word"):
                receipt["focus_correct"] = row["focus_word"] in prediction.split()
            results.append(receipt)
    return results


def summarize(rows):
    counts = {}
    groups = defaultdict(list)
    for row in rows:
        groups[row["mode"],row["split"]].append(row)
    for (mode,split), group in groups.items():
        totals = {field:sum(r[field] for r in group) for field in ("words","characters","char_errors","word_errors")}
        focus = [r["focus_correct"] for r in group if "focus_correct" in r]
        counts.setdefault(mode,{})[split] = dict(clips=len(group),**totals,
              wer=totals["word_errors"]/totals["words"],cer=totals["char_errors"]/totals["characters"],
              exact=sum(r["word_errors"]==0 for r in group),focus_cases=len(focus),focus_correct=sum(focus))
    return counts


def run(features,out,device,epochs,seed,learning_rate,initialize):
    torch.set_num_threads(4)
    torch.manual_seed(seed)
    rows = corpus(features)
    train = [r for r in rows if r["split"]=="train" and r["feasible"]]
    valid = [r for r in rows if r["split"]=="validation"]
    tests = [r for r in rows if r["split"].startswith("test")]
    if not all((train,valid,tests)):
        raise ValueError("Expected nonempty train, validation, and test folds")
    model = Readout(train[0]["x"].shape[-1]).to(device)
    if initialize is not None:
        model.load_state_dict(load_file(initialize/"ctc.safetensors"))
    optimizer = torch.optim.AdamW(model.parameters(),lr=learning_rate,weight_decay=.01)
    order = np.random.default_rng(seed)
    trace = []
    best = float("inf")
    best_epoch = 0
    out.mkdir(parents=True,exist_ok=False)
    if initialize is not None:
        initial = summarize(evaluate(model,valid,device))["matching"]["validation"]
        best = initial["cer"]
        trace.append(dict(epoch=0,validation=initial))
        save_file({key:value.detach().cpu().contiguous() for key,value in model.state_dict().items()},
                  out/"ctc.safetensors")
    for epoch in range(1,epochs+1):
        model.train()
        losses = []
        for group in batches(train,12,order.permutation(len(train))):
            optimizer.zero_grad(set_to_none=True)
            value = loss(model,group,device)
            if not torch.isfinite(value):
                raise RuntimeError(f"Nonfinite CTC loss at epoch {epoch}")
            value.backward()
            nn.utils.clip_grad_norm_(model.parameters(),3.)
            optimizer.step()
            losses.append(value.detach().item())
        seen = summarize(evaluate(model,valid,device))["matching"]["validation"]
        trace.append(dict(epoch=epoch,train_loss=float(np.mean(losses)),validation=seen))
        if seen["cer"]<best:
            best = seen["cer"]
            best_epoch = epoch
            save_file({key:value.detach().cpu().contiguous() for key,value in model.state_dict().items()},
                      out/"ctc.safetensors")
        dump(out/"training.json",dict(trace=trace,best_epoch=best_epoch,train_count=len(train),seed=seed,
             learning_rate=learning_rate,initialize=str(initialize) if initialize else None,
             skipped_infeasible=[r["id"] for r in rows if r["split"]=="train" and not r["feasible"]]))
        if epoch%4==0:
            print(f"epoch {epoch}: validation CER {seen['cer']:.3f}, WER {seen['wer']:.3f}",flush=True)
        if epoch-best_epoch>=8:
            break

    model.load_state_dict(load_file(out/"ctc.safetensors"))
    score_test(model,tests,device,features,out,best_epoch)


def score_test(model,tests,device,features,out,best_epoch):
    generated = []
    for mode in ("matching","wrong","reversed","zero"):
        generated.extend(evaluate(model,tests,device,mode))
    dump(out/"transcripts.json",generated)
    metrics = summarize(generated)
    dump(out/"scores.json",dict(encoder=json.loads((features/"source.json").read_text()),
                               feature_width=tests[0]["x"].shape[-1],best_epoch=best_epoch,metrics=metrics,
                               control="The Qwen decoder and audio-tower weights were not trained by this probe."))
    print(metrics,flush=True)


@torch.inference_mode()
def predict_file(features,checkpoint,device):
    array = np.load(features,allow_pickle=False).astype(np.float32)
    weights = load_file(checkpoint/"ctc.safetensors")
    dimensions = weights["projection.0.weight"].numel()
    if array.ndim!=2 or array.shape[1]!=dimensions or not len(array) or not np.isfinite(array).all():
        raise ValueError(f"Expected a finite [audio frames, {dimensions}] feature array")
    model = Readout(dimensions).to(device).eval()
    model.load_state_dict(weights)
    signal = torch.from_numpy(array).to(device)
    print(collapse(model(signal[None])[0].argmax(dim=-1).cpu().tolist()))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("features",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--device",default="mps",choices=("mps","cpu"))
    parser.add_argument("--epochs",type=int,default=32)
    parser.add_argument("--seed",type=int,default=SEED)
    parser.add_argument("--learning-rate",type=float,default=.0015)
    parser.add_argument("--initialize",type=Path)
    parser.add_argument("--evaluate-only",type=Path)
    parser.add_argument("--predict",action="store_true")
    args = parser.parse_args()
    if args.predict:
        predict_file(args.features,args.out,args.device)
    elif args.evaluate_only:
        torch.set_num_threads(4)
        held = [row for row in corpus(args.features) if row["split"].startswith("test")]
        model = Readout(held[0]["x"].shape[-1]).to(args.device)
        model.load_state_dict(load_file(args.evaluate_only/"ctc.safetensors"))
        args.out.mkdir(parents=True,exist_ok=False)
        best = json.loads((args.evaluate_only/"training.json").read_text())["best_epoch"]
        score_test(model,held,args.device,args.features,args.out,best)
    else:
        run(args.features,args.out,args.device,args.epochs,args.seed,args.learning_rate,args.initialize)
