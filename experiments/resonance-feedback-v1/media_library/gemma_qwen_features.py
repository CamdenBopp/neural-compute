"""Cache frozen Gemma 4 audio tokens for training the Qwen audio attachment."""
import argparse
from hashlib import sha256
import json
from math import gcd
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read
from scipy.signal import resample_poly
import torch
from transformers import Gemma4AudioFeatureExtractor, Gemma4AudioModel

ENCODER = "rnagabh/gemma4-audio-encoder"
REVISION = "e3fb768d7c9e7aff20429cafa5739f58d29d985f"
RATE = 16000


def wave(path):
    rate, pcm = read(path)
    if pcm.ndim != 1 or pcm.dtype != np.int16:
        raise ValueError(f"Expected mono int16 speech: {path}")
    divisor = gcd(rate,RATE)
    return resample_poly(pcm.astype(np.float32)/32768,RATE//divisor,rate//divisor)


def materials(root,count,stock=None):
    rows = json.loads((root/"manifest.json").read_text())
    train = [r for r in rows if r["split"]=="train"]
    rng = np.random.default_rng(12405)
    order = rng.permutation(len(train))[:count+24]
    validation = set(order[:24])
    selected = [dict(train[i],split="validation" if i in validation else "train") for i in order]
    selected.extend(r for r in rows if r["split"]=="test")
    result = [dict(r,source=str(root/"recordings"/f"{r['id']}.wav")) for r in selected]
    if stock:
        test = json.loads((stock/"audio.json").read_text())
        result.extend(dict(id="stock-"+r["uid"],text=r["text"],split="test-stock",source=r["files"]["stock"])
                      for r in test)
    if len({r["id"] for r in result})!=len(result) or any(not Path(r["source"]).is_file() for r in result):
        raise ValueError("Missing or repeated audio source")
    return result


class AudioEncoder:
    def __init__(self, device, tap="projected"):
        torch.set_num_threads(4)
        self.device = torch.device(device)
        self.extractor = Gemma4AudioFeatureExtractor.from_pretrained(ENCODER,revision=REVISION,local_files_only=True)
        self.tower,self.load_receipt = Gemma4AudioModel.from_pretrained(
            ENCODER,revision=REVISION,dtype=torch.float32,output_loading_info=True,local_files_only=True)
        issues = {key:str(value) for key,value in self.load_receipt.items() if value}
        if issues:
            raise RuntimeError(f"Encoder checkpoint did not load exactly: {issues}")
        self.tower.eval().to(self.device)
        self.tap = tap

    @torch.inference_mode()
    def __call__(self, signal):
        data = self.extractor([signal],sampling_rate=RATE,return_tensors="pt",truncation=False)
        captured = []
        handle = None
        if self.tap=="hidden":
            handle = self.tower.output_proj.register_forward_pre_hook(lambda _, args:captured.append(args[0]))
        try:
            output = self.tower(data["input_features"].to(self.device),data["input_features_mask"].to(self.device))
        finally:
            if handle is not None:
                handle.remove()
        source = captured[0] if self.tap=="hidden" else output.last_hidden_state
        dims = 1024 if self.tap=="hidden" else 1536
        encoded = source[0][output.attention_mask[0]]
        if encoded.shape[0]<2 or encoded.shape[1]!=dims or not bool(torch.isfinite(encoded).all()):
            raise ValueError(f"Unexpected encoder output {tuple(encoded.shape)}")
        return encoded.cpu().numpy().astype(np.float16)


def run(root,count,stock,out,device,tap):
    rows = materials(root,count,stock)
    encoder = AudioEncoder(device,tap)
    out.mkdir(parents=True,exist_ok=False)
    (out/"features").mkdir()
    for i,row in enumerate(rows,1):
        signal = wave(row["source"])
        if len(signal)>RATE*12:
            raise ValueError(f"Unexpected long pilot audio: {row['id']}")
        encoded = encoder(signal)
        destination = out/"features"/f"{row['id']}.npy"
        np.save(destination,encoded,allow_pickle=False)
        row.update(features=str(destination),audio_tokens=len(encoded),duration_seconds=len(signal)/RATE)
        if i%24==0:
            print(f"{i}/{len(rows)} utterances encoded",flush=True)
    payload = json.dumps(rows,indent=2)+"\n"
    (out/"manifest.json").write_text(payload)
    (out/"source.json").write_text(json.dumps(dict(encoder=ENCODER,revision=REVISION,device=device,
        tap=tap,output_dims=1024 if tap=="hidden" else 1536,sample_rate=RATE,
        manifest_sha256=sha256(payload.encode()).hexdigest()),indent=2)+"\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--train",type=int,default=192)
    parser.add_argument("--stock",type=Path)
    parser.add_argument("--device",choices=("cpu","mps"),default="mps")
    parser.add_argument("--tap",choices=("projected","hidden"),default="projected")
    parser.add_argument("--single",action="store_true",
                        help="Read the positional source as a WAV and write one .npy embedding sequence")
    args = parser.parse_args()
    if args.single:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        np.save(args.out,AudioEncoder(args.device,args.tap)(wave(args.root)),allow_pickle=False)
    else:
        run(args.root,args.train,args.stock,args.out,args.device,args.tap)
