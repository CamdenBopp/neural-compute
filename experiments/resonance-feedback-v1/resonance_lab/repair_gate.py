"""Learn when to leave a generated word alone, using disjoint development contrasts."""
import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read

from media_library.unified_speech_strategy import load,save

TRIAL="context-listening"
BASE="planted"


def acoustic(file,interval):
    rate,pcm=read(file)
    start,stop=interval
    signal=pcm[start:stop].astype(np.float64)/32768
    shifted=signal-np.mean(signal)
    spectrum=abs(np.fft.rfft(shifted*np.hanning(len(shifted)),n=2048))**2
    hz=np.fft.rfftfreq(2048,1/rate)
    total=max(1e-8,float(spectrum.sum()))
    rules=[(0,450),(450,1400),(1400,2800),(2800,4000),(4000,5300)]
    bands=[np.log(max(1e-7,float(spectrum[(hz>=lo)&(hz<hi)].sum())/total)) for lo,hi in rules]
    thirds=np.array_split(signal,3)
    envelopes=[np.log(max(1e-5,float(np.sqrt(np.mean(part**2))))) for part in thirds]
    return np.array(bands+envelopes),signal


def features(row):
    a,first=acoustic(row["files"][BASE],row["intervals"][-1])
    b,second=acoustic(row["files"][TRIAL],row["intervals"][-1])
    start,*_,end=row["trace"][TRIAL]
    distance=np.sqrt(np.mean((first-second)**2))
    return np.r_[start,end-start,np.log1p(distance*100),a,b-a], not np.array_equal(first,second)


def fit(x,y):
    center=x.mean(axis=0)
    scale=x.std(axis=0).clip(min=.04)
    features=np.column_stack([np.ones(len(x)),(x-center)/scale])
    ridge=np.eye(features.shape[1])*8
    ridge[0,0]=0
    weights=np.linalg.solve(features.T@features+ridge,features.T@y)
    return center,scale,weights


def predict(model,x):
    center,scale,weights=model
    return weights[0]+((x-center)/scale)@weights[1:]


def calibrate(pred,y,changed):
    cuts=np.unique(np.r_[pred,max(pred)+1])
    def objective(cut):
        take=(pred>=cut)&changed
        return int(y[take].sum()),-int(np.sum(y[take]<0)),-int(take.sum())
    threshold=max(cuts,key=objective)
    selected=(pred>=threshold)&changed
    return float(threshold),dict(accepted=int(selected.sum()),net_recoveries=int(y[selected].sum()),
                                 gains=int(np.sum(y[selected]>0)),harms=int(np.sum(y[selected]<0)))


def run(development,dev_scores,held,out):
    out.mkdir(parents=True,exist_ok=False)
    dev=[r for r in load(development/"audio.json") if TRIAL in r["files"]]
    evaluation=[r for r in load(held/"audio.json") if TRIAL in r["files"]]
    words=lambda rows: {r[k] for r in rows for k in ("word","alternate")}
    if words(dev)&words(evaluation):
        raise ValueError("Cannot train the gate on evaluation words")
    grades={(r["uid"],r["arm"]):r["correct"] for r in load(dev_scores/"grades.json")}
    data=[features(row) for row in dev]
    x=np.stack([v[0] for v in data])
    changed=np.array([v[1] for v in data])
    y=np.array([int(grades[row["uid"],TRIAL])-int(grades[row["uid"],BASE]) for row in dev])
    groups=np.array([r["pair_id"] for r in dev])
    oof=np.empty(len(dev))
    for group in np.unique(groups):
        pool=groups!=group
        oof[~pool]=predict(fit(x[pool],y[pool]),x[~pool])
    model=fit(x,y)
    threshold,stats=calibrate(oof,y,changed)
    confidence_threshold,control_stats=calibrate(x[:,1],y,changed)
    center,scale,weights=model
    np.savez(out/"gate.npz",center=center,scale=scale,weights=weights,threshold=threshold,
             confidence_threshold=confidence_threshold)
    save(out/"protocol.json",dict(dev_word_pairs=len(set(groups)),dev_candidates=len(dev),
         dev_source="Disjoint word-pair contrasts graded by frozen phonetic CTC.",
         objective="Predict +1 for recovery, -1 for harm, and 0 for no change on the development contrast. "
                   "Tune the action threshold on leave-one-word-pair-out predictions only.",
         regularizer=8,threshold=threshold,confidence_threshold=confidence_threshold,
         crossfit_learned=stats,calibrated_confidence_only=control_stats,
         inference_inputs="Generated word audio before and after the edit, and the existing observer trace. "
                          "No audio recording, held labels or external recognition calls enter the gate."))
    outputs=[]
    decisions=[]
    for row in evaluation:
        vector,changed=features(row)
        value=float(predict(model,vector))
        use=bool(changed and value>=threshold)
        simple=bool(changed and vector[1]>=confidence_threshold)
        paths={k:row["files"][k] for k in (BASE,TRIAL)}
        paths.update({"learned-gate":paths[TRIAL if use else BASE],
                      "confidence-only-gate":paths[TRIAL if simple else BASE]})
        outputs.append(dict(row,files=paths))
        decisions.append(dict(uid=row["uid"],predicted_net_effect=value,changed=changed,
                              learned_accepted=use,confidence_only_accepted=simple))
    save(out/"audio.json",outputs)
    save(out/"decisions.json",decisions)
    print("Development cross-fit",stats,"held accepted",sum(r["learned_accepted"] for r in decisions),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("development",type=Path)
    parser.add_argument("dev_scores",type=Path)
    parser.add_argument("held",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    run(args.development,args.dev_scores,args.held,args.out)
