"""Train and evaluate a Gemma audio projector and Qwen3 LoRA on Apple Silicon."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm import load
from mlx_lm.models.cache import make_prompt_cache
from mlx_lm.tuner.lora import LoRALinear
import numpy as np

DEFAULT_BASE = Path("artifacts/executable/model-qwen3-4b-upstream-template.json")
INSTRUCTION = "Transcribe the speech verbatim. Output only the words you hear."
MARKER = "[[AUDIO_SEQUENCE]]"
SEED = 12903


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    path.write_text(json.dumps(value,indent=2)+"\n")


class AttachedQwen(nn.Module):
    def __init__(self, decoder, tokenizer):
        super().__init__()
        self.decoder = decoder
        self.decoder.freeze()
        self.projector = nn.Sequential(nn.LayerNorm(1536),nn.Linear(1536,decoder.args.hidden_size))
        sample = self.decoder.model.embed_tokens(mx.array([37,1227,3141,2404,558,5115]))
        self.embedding_rms = float(mx.sqrt(mx.mean(sample.astype(mx.float32)**2)).item())
        self.tokenizer = tokenizer
        rendered = tokenizer.apply_chat_template(
            [{"role":"user","content":f"{INSTRUCTION}\n{MARKER}"}],tokenize=False,add_generation_prompt=True)
        front,back = rendered.split(MARKER)
        self._front = mx.array(tokenizer.encode(front,add_special_tokens=False))
        self._tail = mx.array(tokenizer.encode(back,add_special_tokens=False))

    def add_lora(self):
        for layer in self.decoder.model.layers[-4:]:
            for name in ("q_proj","v_proj"):
                original = getattr(layer.self_attn,name)
                adapted = LoRALinear.from_base(original,r=8,scale=2.)
                adapted.linear.freeze()
                setattr(layer.self_attn,name,adapted)

    def embeddings(self, audio, extra):
        left = self.decoder.model.embed_tokens(self._front)
        right = self.decoder.model.embed_tokens(mx.concatenate((self._tail,extra)))
        mapped = self.projector(audio.astype(mx.float32))
        rms = mx.sqrt(mx.mean(mapped**2,axis=-1,keepdims=True)+1e-6)
        soft = (self.embedding_rms*mapped/rms).astype(left.dtype)
        return mx.concatenate((left,soft,right))[None]

    def loss(self, audio, text):
        sequence = self.embeddings(audio,text[:-1])
        hidden = self.decoder.model(None,input_embeddings=sequence)[:,-len(text):,:]
        logits = self.head(hidden)[0].astype(mx.float32)
        return nn.losses.cross_entropy(logits,text,reduction="mean")

    def head(self, hidden):
        if self.decoder.args.tie_word_embeddings:
            return self.decoder.model.embed_tokens.as_linear(hidden)
        return self.decoder.lm_head(hidden)

    def answer(self, audio, max_tokens):
        empty = mx.array([],dtype=mx.int32)
        return self.answer_embeddings(self.embeddings(audio,empty),max_tokens)

    def answer_embeddings(self, sequence, max_tokens):
        cache = make_prompt_cache(self.decoder)
        hidden = self.decoder.model(None,cache=cache,input_embeddings=sequence)
        state = self.head(hidden[:,-1:,:])
        result = []
        eos = set(self.tokenizer.eos_token_ids)
        for _ in range(max_tokens):
            token = mx.argmax(state[0,-1]).item()
            if token in eos:
                break
            result.append(token)
            state = self.decoder(mx.array([[token]]),cache=cache)
        return self.tokenizer.decode(result).strip()


def load_model(base):
    model, tokenizer = load(read(base)["path"])
    return AttachedQwen(model,tokenizer)


def samples(model,features):
    rows = read(features/"manifest.json")
    for row in rows:
        row["x"] = mx.array(np.load(row["features"],allow_pickle=False))
        row["y"] = mx.array(model.tokenizer.encode(row["text"],add_special_tokens=False)+[model.tokenizer.eos_token_id])
    return rows


def checkpoint(model,file):
    partial = file.with_suffix(".pending.safetensors")
    mx.save_safetensors(str(partial),dict(tree_flatten(model.trainable_parameters())))
    partial.replace(file)


def validation(model,items):
    return sum(float(model.loss(row["x"],row["y"]).item()) for row in items)/len(items)


def run_training(features,base,out,bridge_steps,lora_steps,from_bridge=None):
    mx.random.seed(SEED)
    rng = np.random.default_rng(SEED)
    model = load_model(base)
    rows = samples(model,features)
    train = [r for r in rows if r["split"]=="train"]
    dev = [r for r in rows if r["split"]=="validation"][:8]
    out.mkdir(parents=True,exist_ok=False)
    registration = dict(qwen=read(base),encoder=read(features/"source.json"),random_seed=SEED,
                        training_ids=[r["id"] for r in train],validation_ids=[r["id"] for r in dev],
                        bridge_steps=bridge_steps,lora_steps=lora_steps,adapter_rank=8,lora_attention_layers=4,
                        prior_bridge=str(from_bridge) if from_bridge else None)
    save(out/"config.json",registration)
    if from_bridge is not None:
        model.load_weights(str(from_bridge),strict=False)
        checkpoint(model,out/"bridge.safetensors")
    loss_log = []
    initial = validation(model,dev)
    print(f"Initial validation loss {initial:.4f}",flush=True)
    for name,steps,rate in (("bridge",bridge_steps,.0012),("joint",lora_steps,.00025)):
        if steps==0:
            continue
        if name=="joint":
            model.add_lora()
        trainable = [key for key,_ in tree_flatten(model.trainable_parameters())]
        unexpected = [key for key in trainable if not key.startswith("projector.") and ".lora_" not in key]
        if unexpected:
            raise ValueError(f"Found unexpected trainable keys: {unexpected}")
        if name=="joint" and sum(".lora_" in key for key in trainable)!=16:
            raise ValueError(f"Expected Q and V LoRAs on four layers, found keys {trainable}")
        grad = nn.value_and_grad(model,lambda t,x,y:t.loss(x,y))
        optimizer = optim.AdamW(learning_rate=rate)
        order = np.empty(0,dtype=int)
        for step in range(1,steps+1):
            if not len(order):
                order = rng.permutation(len(train))
            index,order = order[0],order[1:]
            example = train[index]
            loss,gradients = grad(model,example["x"],example["y"])
            optimizer.update(model,gradients)
            mx.eval(loss,model.trainable_parameters(),optimizer.state)
            if not np.isfinite(loss.item()):
                raise RuntimeError(f"Training diverged at {name} step {step}")
            if step==1 or step%24==0 or step==steps:
                value = validation(model,dev)
                print(f"{name} {step}/{steps} training loss {loss.item():.4f} validation {value:.4f}",flush=True)
                loss_log.append(dict(stage=name,step=step,train_loss=loss.item(),validation_loss=value))
                checkpoint(model,out/f"{name}.safetensors")
                save(out/"loss.json",dict(initial_validation_loss=initial,checkpoints=loss_log))
    return model


def tokens(text):
    return re.findall(r"[a-z0-9]+",text.lower())


def error_count(target,hypothesis):
    row = list(range(len(hypothesis)+1))
    for i,word in enumerate(target,1):
        following = [i]
        for j,guess in enumerate(hypothesis,1):
            following.append(min(following[-1]+1,row[j]+1,row[j-1]+(word!=guess)))
        row = following
    return row[-1]


def run_evaluation(features,out,base,max_tokens,limit_stock):
    model = load_model(base)
    test = [row for row in samples(model,features) if row["split"].startswith("test")]
    test = [row for row in test if row["split"]=="test"] + [
        row for row in test if row["split"]=="test-stock"][:limit_stock]
    metrics = defaultdict(list)
    raw = []
    for arm in ("untrained","bridge","joint","joint_no_audio","joint_shuffled"):
        if arm=="bridge":
            model.load_weights(str(out/"bridge.safetensors"),strict=False)
        if arm=="joint":
            if not (out/"joint.safetensors").exists():
                break
            model.add_lora()
            model.load_weights(str(out/"joint.safetensors"),strict=False)
        for i,row in enumerate(test):
            signal = row["x"]
            if arm=="joint_no_audio":
                signal = mx.zeros_like(signal)
            elif arm=="joint_shuffled":
                donor = test[(i+1)%len(test)]
                signal = donor["x"]
            transcription = model.answer(signal,max_tokens)
            reference = tokens(row["text"])
            errors = error_count(reference,tokens(transcription))
            receipt = dict(uid=row["id"],split=row["split"],arm=arm,expected=row["text"],
                           transcript=transcription,words=len(reference),errors=errors)
            raw.append(receipt)
            metrics[arm,row["split"]].append(receipt)
        print(arm,{split:sum(r["errors"] for r in records) for (mode,split),records in metrics.items() if mode==arm},flush=True)
        save(out/"transcripts.json",raw)
    summary = {}
    for (arm,split),records in metrics.items():
        words = sum(r["words"] for r in records)
        errors = sum(r["errors"] for r in records)
        summary.setdefault(arm,{})[split] = dict(clips=len(records),words=words,errors=errors,
                                                wer=errors/words,exact=sum(r["errors"]==0 for r in records))
    save(out/"scores.json",summary)


def predict_file(features,out,base,max_tokens):
    model = load_model(base)
    path = out/"joint.safetensors"
    if path.is_file():
        model.add_lora()
    else:
        path = out/"bridge.safetensors"
    model.load_weights(str(path),strict=False)
    sequence = np.load(features,allow_pickle=False)
    if sequence.ndim!=2 or sequence.shape[1]!=1536 or not 0<len(sequence) or not np.isfinite(sequence).all():
        raise ValueError("Expected a finite [audio tokens, 1536] array")
    print(model.answer(mx.array(sequence),max_tokens))


def probe_audio(features,out,base):
    model = load_model(base)
    rows = [row for row in samples(model,features) if row["split"].startswith("test")]
    receipts = []
    for stage in ("bridge","joint"):
        if stage=="joint":
            model.add_lora()
        model.load_weights(str(out/f"{stage}.safetensors"),strict=False)
        for row in rows:
            related = [other for other in rows if other["split"]==row["split"] and other["text"]!=row["text"]]
            alien = min(related,key=lambda other:abs(len(other["x"])-len(row["x"])))
            x = row["x"]
            donor = alien["x"]
            index = mx.array(np.rint(np.linspace(0,len(donor)-1,len(x))).astype(np.int32))
            modes = {"matching":x,"wrong":donor[index],"reversed":x[::-1],"zero":mx.zeros_like(x)}
            values = {arm:float(model.loss(signal,row["y"]).item()) for arm,signal in modes.items()}
            receipts.append(dict(uid=row["id"],split=row["split"],stage=stage,wrong_audio=alien["id"],
                                 matching_tokens=len(x),loss=values))
    summary = {}
    for stage in ("bridge","joint"):
        summary[stage] = {}
        for split in ("test","test-stock"):
            matched = [r for r in receipts if r["stage"]==stage and r["split"]==split]
            summary[stage][split] = dict(cases=len(matched),mean_losses={
                key:float(np.mean([r["loss"][key] for r in matched]))
                for key in ("matching","wrong","reversed","zero")}, audio_preferred={
                key:sum(r["loss"]["matching"]<r["loss"][key] for r in matched)
                for key in ("wrong","reversed","zero")})
    save(out/"audio-probe.json",dict(aggregates=summary,rows=receipts))
    print(summary,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("features",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--base",type=Path,default=DEFAULT_BASE)
    parser.add_argument("--bridge-steps",type=int,default=192)
    parser.add_argument("--lora-steps",type=int,default=144)
    parser.add_argument("--from-bridge",type=Path)
    parser.add_argument("--evaluate",action="store_true")
    parser.add_argument("--predict",action="store_true")
    parser.add_argument("--probe-audio",action="store_true")
    parser.add_argument("--max-tokens",type=int,default=48)
    parser.add_argument("--limit-stock",type=int,default=12)
    args = parser.parse_args()
    if args.predict:
        predict_file(args.features,args.out,args.base,args.max_tokens)
    elif args.probe_audio:
        probe_audio(args.features,args.out,args.base)
    elif args.evaluate:
        run_evaluation(args.features,args.out,args.base,args.max_tokens,args.limit_stock)
    else:
        if args.from_bridge and args.bridge_steps!=0:
            parser.error("Use --bridge-steps 0 when continuing from a saved bridge")
        run_training(args.features,args.base,args.out,args.bridge_steps,args.lora_steps,args.from_bridge)
