"""Extract frame spans for character-aligned audio-to-token training."""
import argparse
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file

from .gemma_audio_ctc import LABELS, VOCABULARY, Readout, corpus, dump


def forced_path(log_probs, labels):
    """Best valid CTC path, retaining label positions and repeated letters."""
    steps, _ = log_probs.shape
    states = np.zeros(2*len(labels)+1,dtype=np.int32)
    states[1::2] = labels
    allowed = np.r_[False,False,(states[2:]!=0)&(states[2:]!=states[:-2])]
    best = np.full(len(states),-np.inf)
    best[0] = log_probs[0,0]
    best[1] = log_probs[0,states[1]]
    back = np.zeros((steps,len(states)),dtype=np.int8)
    for frame in range(1,steps):
        previous = np.stack((best,np.r_[-np.inf,best[:-1]],
                             np.where(allowed,np.r_[-np.inf,-np.inf,best[:-2]],-np.inf)))
        choice = previous.argmax(axis=0)
        back[frame] = choice
        best = previous[choice,np.arange(len(states))]+log_probs[frame,states]
    index = int(len(states)-1 - (best[-2]>best[-1]))
    if not np.isfinite(best[index]):
        raise ValueError("No valid alignment path")
    route = np.zeros(steps,dtype=np.int32)
    for frame in range(steps-1,-1,-1):
        route[frame] = index
        index -= int(back[frame,index])
    spans = []
    for i in range(len(labels)):
        frames = np.flatnonzero(route==2*i+1)
        spans.append([int(frames[0]),int(frames[-1]+1)])
    return spans


def greedy_path(log_probs):
    tokens = np.argmax(log_probs,axis=-1)
    starts = np.r_[0,np.flatnonzero(tokens[1:]!=tokens[:-1])+1,len(tokens)]
    letters,spans = [],[]
    for first,last in zip(starts[:-1],starts[1:],strict=True):
        token = tokens[first]
        if token:
            letters.append(VOCABULARY[token-1])
            spans.append([int(first),int(last)])
    # Match CTC scoring normalization, without losing the frame mapping.
    indices = [i for i,c in enumerate(letters)
               if c!=" " or (i and letters[i-1]!=" " and any(t!=" " for t in letters[i+1:]))]
    return "".join(letters[i] for i in indices),[spans[i] for i in indices]


@torch.inference_mode()
def run(features,checkpoint,out,device):
    torch.set_num_threads(4)
    records = corpus(features)
    model = Readout(records[0]["x"].shape[-1]).to(device).eval()
    model.load_state_dict(load_file(checkpoint/"ctc.safetensors"))
    prepared = []
    for row in records:
        sequence = model(row["x"][None].to(device)).log_softmax(dim=-1)[0].cpu().numpy()
        hypothesis,segments = greedy_path(sequence)
        receipt = dict(uid=row["id"],features=row["features"],split=row["split"],
                       reference=row["reference"],greedy=hypothesis,greedy_spans=segments,
                       frame_count=len(sequence))
        if row["split"] in ("train","validation") and row["feasible"]:
            target = np.asarray([LABELS[c] for c in row["reference"]])
            receipt["reference_spans"] = forced_path(sequence,target)
        prepared.append(receipt)
    out.mkdir(parents=True,exist_ok=False)
    dump(out/"spans.json",prepared)
    dump(out/"protocol.json",dict(training_references=True,validation_references=True,
         test_reference_frames_built=False,readout_checkpoint=str(checkpoint),features=str(features),
         note="Greedy test spans come from changes in CTC emissions. Test text is added to the receipt for later scoring only."))
    print("Prepared",len(prepared),"utterances",flush=True)


@torch.inference_mode()
def predict_spans(features,checkpoint,out,device):
    torch.set_num_threads(4)
    frame_sequence=np.load(features,allow_pickle=False).astype(np.float32)
    if frame_sequence.ndim!=2 or not len(frame_sequence) or not np.isfinite(frame_sequence).all():
        raise ValueError("Expected a finite [frames, audio features] array")
    model=Readout(frame_sequence.shape[-1]).to(device).eval()
    model.load_state_dict(load_file(checkpoint/"ctc.safetensors"))
    signal=torch.from_numpy(frame_sequence).to(device)
    log_probs=model(signal[None])[0].log_softmax(dim=-1).cpu().numpy()
    text,spans=greedy_path(log_probs)
    out.parent.mkdir(parents=True,exist_ok=True)
    dump(out,dict(features=str(features),greedy=text,greedy_spans=spans,frame_count=len(frame_sequence)))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ("features","checkpoint","out"):
        parser.add_argument(field,type=Path)
    parser.add_argument("--device",choices=("cpu","mps"),default="mps")
    parser.add_argument("--single",action="store_true")
    args=parser.parse_args()
    if args.single:
        predict_spans(args.features,args.checkpoint,args.out,args.device)
    else:
        run(args.features,args.checkpoint,args.out,args.device)
