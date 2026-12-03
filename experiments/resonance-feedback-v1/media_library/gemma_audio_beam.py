"""Generate an audio-constrained text lattice for Qwen rescoring."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file

from .gemma_audio_ctc import Readout, VOCABULARY, corpus, distance, dump

NEG = float("-inf")


def add(a,b):
    return float(np.logaddexp(a,b))


def hypotheses(log_prob,beam_width,top_tokens):
    beams = {(): (0.,NEG)}
    for frame in log_prob:
        selected = set(np.argsort(frame)[-top_tokens:].tolist())
        next_beams = {}
        for prefix,(blank,other) in beams.items():
            total = add(blank,other)
            new_blank,new_other = next_beams.get(prefix,(NEG,NEG))
            next_beams[prefix] = (add(new_blank,total+frame[0]),new_other)
            # A nonblank repeat without an intervening blank is still the same prefix.
            if prefix:
                token = prefix[-1]
                new_blank,new_other = next_beams[prefix]
                next_beams[prefix] = (new_blank,add(new_other,other+frame[token]))
            for token in selected-{0}:
                probability = blank if prefix and token==prefix[-1] else total
                if not np.isfinite(probability):
                    continue
                extension = prefix+(token,)
                new_blank,new_other = next_beams.get(extension,(NEG,NEG))
                next_beams[extension] = (new_blank,add(new_other,probability+frame[token]))
        beams = dict(sorted(next_beams.items(),key=lambda item:add(*item[1]),reverse=True)[:beam_width])
    unique = {}
    for sequence,scores in beams.items():
        text = " ".join("".join(VOCABULARY[i-1] for i in sequence).strip().split())
        if text:
            unique[text] = add(unique.get(text,NEG),add(*scores))
    return sorted(unique.items(),key=lambda item:item[1],reverse=True)


@torch.inference_mode()
def run(features,checkpoint,out,device,width):
    torch.set_num_threads(4)
    rows = [row for row in corpus(features) if row["split"]!="train"]
    model = Readout(rows[0]["x"].shape[-1]).to(device)
    model.load_state_dict(load_file(checkpoint/"ctc.safetensors"))
    model.eval()
    out.mkdir(parents=True,exist_ok=False)
    exports = []
    for row in rows:
        emissions = model(row["x"][None].to(device))[0].log_softmax(dim=-1).cpu().numpy()
        ranked = hypotheses(emissions,width,10)
        if not ranked:
            ranked = [("",float(emissions[:,0].sum()))]
        options = [dict(text=text,acoustic_score=acoustic_score,word_errors=distance(
                        row["reference"].split(),text.split())) for text,acoustic_score in ranked[:10]]
        exports.append(dict(uid=row["id"],split=row["split"],target=row["reference"],
                            frame_count=len(emissions),words=len(row["reference"].split()),candidates=options))
    dump(out/"lattice.json",exports)
    src=json.loads((features/"source.json").read_text())
    dump(out/"protocol.json",dict(feature_source=src,beam_width=width,frame_top_tokens=10,max_candidates=10,
                                 train_reference_used_by_decoder=False,
          note="CTC prefix beams combine blank and nonblank paths. Reference text is only attached for score evaluation."))
    for role in ("validation","test","test-stock"):
        relevant=[r for r in exports if r["split"]==role]
        print(role,dict(words=sum(r["words"] for r in relevant),
                        beam_errors=sum(r["candidates"][0]["word_errors"] for r in relevant),
                        hindsight_errors=sum(min(c["word_errors"] for c in r["candidates"]) for r in relevant)),
              flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("features",type=Path)
    parser.add_argument("checkpoint",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--device",choices=("cpu","mps"),default="mps")
    parser.add_argument("--beam",type=int,default=20)
    args=parser.parse_args()
    run(args.features,args.checkpoint,args.out,args.device,args.beam)
