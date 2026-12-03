"""Use independent Whisper likelihoods for an explicit two-word contrast."""
import argparse
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly
import torch
import whisper

from media_library.unified_speech_strategy import audio, load, save

from .stop_cue_transfer import POLICIES


def hypotheses(row, tokenizer):
    first = " " + row["text"]
    alternate = row["alternate"] if "alternate" in row else row["alternative"]
    second = " " + " ".join(row["text"].split()[:-1]) + " " + alternate + "."
    prefix = list(tokenizer.sot_sequence_including_notimestamps)
    variants = [tokenizer.encode(text)+[tokenizer.eot] for text in (first,second)]
    common = next((i for i,(a,b) in enumerate(zip(*variants)) if a!=b),0)
    return prefix,variants,common


def log_margins(model, encoded, prompts):
    inputs, receipts = [], []
    for prefix,targets,common in prompts:
        for choice in targets:
            inputs.append(prefix+choice[:-1])
            receipts.append((len(prefix)+common-1,choice[common:]))
    width = max(map(len,inputs))
    tokens = torch.tensor([row+[0]*(width-len(row)) for row in inputs],device=model.device)
    scores = model.logits(tokens,encoded.repeat_interleave(2,dim=0)).float().log_softmax(dim=-1)
    values = []
    for n,(start,wordpieces) in enumerate(receipts):
        index = torch.tensor(wordpieces,device=model.device)
        terms = scores[n,start:start+len(wordpieces),:].gather(1,index[:,None])
        values.append(float(terms.sum().cpu()))
    return np.asarray(values[::2])-np.asarray(values[1::2])


def read_specs(bank, anchors):
    specs = load(bank/"audio.json")
    by_uid = {row["uid"]:row for row in specs}
    stock = [dict(row, alternate=by_uid[row["uid"]]["alternate"]) for row in load(anchors/"audio.json")]
    return [("generated",row,arm,path) for row in specs for arm,path in row["files"].items()] + [
            ("stock",row,arm,path) for row in stock for arm,path in row["files"].items()]


@torch.inference_mode()
def run(bank, anchors, decisions, out, device):
    torch.set_num_threads(3)
    model = whisper.load_model(str(Path.home()/".cache/whisper/small.pt"),device="cpu")
    if device=="mps":
        model.alignment_heads = model.alignment_heads.to_dense()
        model.to(device)
    tokenizer = whisper.tokenizer.get_tokenizer(model.is_multilingual,num_languages=model.num_languages,
                                                language="en",task="transcribe")
    specs = read_specs(bank,anchors)
    options = {row["uid"]:hypotheses(row,tokenizer) for _,row,_,_ in specs}

    def mel(wave):
        return whisper.log_mel_spectrogram(whisper.pad_or_trim(wave),n_mels=model.dims.n_mels)

    silent = model.encoder(mel(np.zeros(16000,dtype=np.float32))[None].to(device))
    silence_prior = {}
    for uid,prompt in options.items():
        silence_prior[uid] = float(log_margins(model,silent,[prompt])[0])
    records = []
    for begin in range(0,len(specs),4):
        batch = specs[begin:begin+4]
        stimuli = [mel(resample_poly(audio(path).astype(np.float32),640,441)) for _,_,_,path in batch]
        encoded = model.encoder(torch.stack(stimuli).to(device))
        raw = log_margins(model,encoded,[options[row["uid"]] for _,row,_,_ in batch])
        for (cohort,row,arm,_),margin in zip(batch,raw,strict=True):
            records.append(dict(uid=row["uid"],cohort=cohort,arm=arm,expected=row["word"],
                                other=row["alternate"],raw_margin=float(margin),
                                silence_adjusted_margin=float(margin-silence_prior[row["uid"]])))
        if begin%64==0:
            print(min(begin+4,len(specs)),"/",len(specs),"closed contrasts scored",flush=True)
    selections = load(decisions/"selections.json")
    active = {(r["uid"],r["arm"]):r for r in records if r["cohort"]=="generated"}
    results = {}
    for metric in ("raw_margin","silence_adjusted_margin"):
        results[metric] = {}
        controls = [r for r in records if r["cohort"]=="stock"]
        results[metric]["stock"] = dict(correct=sum(r[metric]>0 for r in controls),cases=len(controls))
        for policy in POLICIES:
            selected = [active[r["uid"],r["selection"][policy]][metric] for r in selections]
            before = [active[r["uid"],"base"][metric] for r in selections]
            results[metric][policy] = dict(correct=sum(x>0 for x in selected),cases=len(selected),
                rescues=sum(a<=0<b for a,b in zip(before,selected,strict=True)),
                regressions=sum(a>0>=b for a,b in zip(before,selected,strict=True)))
    out.mkdir(parents=True,exist_ok=False)
    save(out/"grades.json",records)
    save(out/"scores.json",dict(checkpoint="small.pt",systems=results,
         note="Compare the two full sentence hypotheses from their first differing token through end of text. "
              "Silence adjustment subtracts their margin with zero audio. Contrast scores are diagnostic and "
              "use the same uncalibrated Whisper checkpoint as the open-transcript test."))
    print(results,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("bank","anchors","decisions","out"):
        parser.add_argument(arg,type=Path)
    parser.add_argument("--device",default="mps",choices=("cpu","mps"))
    args = parser.parse_args()
    run(args.bank,args.anchors,args.decisions,args.out,args.device)
