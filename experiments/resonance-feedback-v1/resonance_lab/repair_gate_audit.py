"""Compare gate choices with held phone grades and an independent grapheme verifier."""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
import torchaudio
from torch.nn.functional import ctc_loss

from media_library.unified_say_diagnostic_asr import read_audio,tokens
from media_library.unified_speech_strategy import load,save

ARMS=("planted","context-listening","learned-gate","confidence-only-gate")


@torch.inference_mode()
def grapheme(rows):
    torch.set_num_threads(4)
    device="mps" if torch.backends.mps.is_available() else "cpu"
    bundle=torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
    model=bundle.get_model().eval().to(device)
    labels={label:i for i,label in enumerate(bundle.get_labels())}
    records={}
    for row in rows:
        targets=[[labels[c] for c in "|".join(tokens(row[key])).upper()] for key in ("text","alternate_text")]
        seen={}
        for arm,file in row["files"].items():
            if file not in seen:
                wave=read_audio(file)
                try:
                    emission,_=model(wave.to(device)[None,:])
                except RuntimeError:
                    if device=="cpu":
                        raise
                    device="cpu"
                    model.to(device)
                    emission,_=model(wave[None,:])
                prob=emission.cpu()[0].log_softmax(-1)
                length=prob.shape[0]
                costs=ctc_loss(prob[:,None,:].repeat(1,2,1),torch.tensor(targets[0]+targets[1]),
                               torch.full((2,),length),torch.tensor([len(x) for x in targets]),
                               blank=0,reduction="none").tolist()
                seen[file]=float(costs[1]-costs[0])
            records[row["uid"],arm]=seen[file]
    return records


def run(folder,frozen,native):
    rows=load(folder/"audio.json")
    choices={r["uid"]:r for r in load(folder/"decisions.json")}
    base=load(frozen/"grades.json")
    original={(r["uid"],r["arm"]):r for r in base}
    natives={r["uid"]:r["files"]["native"] for r in load(native/"native-audio.json")}
    for row in rows:
        row["files"]["native"]=natives[row["uid"]]
    independent=grapheme(rows)
    trials=[]
    summary={j:defaultdict(list) for j in ("phonetic_ctc","grapheme_ctc")}
    for row in rows:
        uid=row["uid"]
        gate=choices[uid]
        for arm in (*ARMS,"native"):
            if arm=="learned-gate":
                effective="context-listening" if gate["learned_accepted"] else "planted"
            elif arm=="confidence-only-gate":
                effective="context-listening" if gate["confidence_only_accepted"] else "planted"
            else:
                effective=arm
            old=original[uid,effective]
            metrics=dict(phonetic_ctc=old["margin"],grapheme_ctc=independent[uid,arm])
            record=dict(uid=uid,arm=arm,effective=effective,metrics=metrics)
            trials.append(record)
            for judge,value in metrics.items():
                summary[judge][arm].append(value)
    out={judge:{arm:dict(cases=len(values),correct=sum(v>0 for v in values),
                           median_margin=float(np.median(values))) for arm,values in scores.items()}
         for judge,scores in summary.items()}
    for judge,scores in summary.items():
        baseline=scores["planted"]
        for arm,values in scores.items():
            out[judge][arm].update(recovered=sum(a<=0<b for a,b in zip(baseline,values,strict=True)),
                                   newly_wrong=sum(a>0>=b for a,b in zip(baseline,values,strict=True)))
    save(folder/"held-grades.json",trials)
    save(folder/"held-scores.json",out)
    save_agreement(folder,trials)
    print(out,flush=True)


def save_agreement(folder,trials):
    agreement={}
    for arm in sorted({r["arm"] for r in trials}):
        rows=[r["metrics"] for r in trials if r["arm"]==arm]
        correct=[(row["phonetic_ctc"]>0,row["grapheme_ctc"]>0) for row in rows]
        agreement[arm]=dict(cases=len(rows),both_correct=sum(a and b for a,b in correct),
                            both_wrong=sum(not a and not b for a,b in correct),
                            only_phonetic=sum(a and not b for a,b in correct),
                            only_grapheme=sum(b and not a for a,b in correct))
    save(folder/"judge-agreement.json",agreement)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--frozen",type=Path,required=True)
    parser.add_argument("--native",type=Path,required=True)
    args=parser.parse_args()
    run(args.out,args.frozen,args.native)
