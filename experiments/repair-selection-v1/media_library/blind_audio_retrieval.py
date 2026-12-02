"""Identify which spatial feature explains sparse audio examples without receiving a family key."""
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from . import paired_hinge_transfer as previous

ROOT=previous.audio.transfer.study.OUT
SOURCE=ROOT/"paired-modal-szq5gnic"
N=4093
LENGTHS=(503,1009,2003)
BUDGETS=(4,8,16)


def design(t):
    return np.column_stack([t,np.ones(len(t))])


def load_bank():
    bank=[]
    for i in range(48):
        with np.load(SOURCE/f"visual-{i}.npz") as w:
            bank.append(w["hidden"][[0,2],0])
    return np.asarray(bank)


def fit(bank,t,y):
    x=design(t)
    feats=np.maximum(x@bank.T,0).T
    z=np.concatenate([np.broadcast_to(x,(len(bank),*x.shape)),feats[:,:,None]],axis=2)
    read=(np.linalg.pinv(z,rcond=1e-10)@y[:,None])[:,:,0]
    residual=(z@read[:,:,None])[:,:,0]-y
    return read,(residual**2).mean(1)


def predict(bank,read,t):
    x=design(t)
    return read[:,:2]@x.T+read[:,2,None]*np.maximum(bank@x.T,0)


def score(model,k,levels):
    h,r=model
    scores=[]
    for n in LENGTHS:
        t=np.linspace(0,1,n)
        ix=np.rint(predict(h[None,:],r[None,:],t)[0]*(n-1)).clip(0,n-1)
        ref=np.rint(np.interp(t,[0,k,1],levels)*(n-1))
        scores.append(float((ix==ref).mean()))
    return np.mean(scores)


def select(err):
    return np.flatnonzero(err<=err.min()+1e-16)[0]


def observations(rng,k,levels):
    pcm=rng.choice(31000,N,replace=False).astype('int16')
    lookup=np.full(31000,-1,dtype=int)
    lookup[pcm]=np.arange(N)
    def teacher(pos):
        ix=np.rint(np.interp(pos/(N-1),[0,k,1],levels)*(N-1)).astype(int)
        return lookup[pcm[ix]]/(N-1)
    return teacher


def cases():
    k=np.array(json.loads((SOURCE/"protocol.json").read_text())["anchors"])
    new=np.random.default_rng(5317).uniform(.18,.82,len(k))
    return k,new


def run():
    out=Path(tempfile.mkdtemp(prefix="blind-retrieval-",dir=ROOT))
    k,new=cases()
    plan=dict(bank=str(SOURCE.name),sha256=[hashlib.sha256((SOURCE/f"visual-{i}.npz").read_bytes()).hexdigest() for i in range(48)],
              states=["existing family, fresh audio endpoints and samples","novel continuous bend"],
              candidate_order="fixed permutation seed 669, independent of task identity",budgets=BUDGETS,
              tests=LENGTHS,probes="uniform without replacement; permutation seed 9000+task+1000*cohort",
              arms=["blind","removed","uniform48","supplied","blind-tune","uniform48-tune"],
              replacement="remove the paired skill and duplicate a different candidate; 47 unique alternatives",
              primary="existing-family agreement blind vs uniform48 at 8 labels; top-1 family retrieval also tracked",
              fresh_knots=new.tolist(),source_length=N)
    (out/"protocol.json").write_text(json.dumps(plan,indent=2))
    bank=load_bank()
    order=np.random.default_rng(669).permutation(len(bank))
    native=np.column_stack([np.ones(48),-np.linspace(.18,.82,48)])
    records=[]
    for cohort,knots in enumerate([k,new]):
        for i,knot in enumerate(knots):
            rng=np.random.default_rng(9000+i+1000*cohort)
            levels=rng.uniform([.60,.03,.60],[.95,.35,.95])
            teacher=observations(rng,knot,levels)
            pos=rng.permutation(N)[:max(BUDGETS)]
            for b in BUDGETS:
                t=pos[:b]/(N-1)
                y=teacher(pos[:b])
                for arm in plan["arms"]:
                    if arm=="supplied" and cohort:
                        continue
                    ids=order.copy()
                    if arm=="removed":
                        if cohort:
                            continue
                        ids[ids==i]=(i+1)%len(bank)
                    hs=(native if arm.startswith("uniform") else bank)[ids]
                    read,err=fit(hs,t,y)
                    pick=np.flatnonzero(ids==i)[0] if arm=="supplied" else select(err)
                    h,r=hs[pick],read[pick]
                    if arm.endswith("-tune"):
                        h,r=previous.audio.optimize(design(t),y[:,None],h[:,None])
                        h,r=h[:,0],r[:,0]
                    records.append(dict(cohort=cohort,task=i,budget=b,arm=arm,choice=int(ids[pick]),
                        best_mse=float(err[pick]),agreement=score((h,r),knot,levels)))
    (out/"results.json").write_text(json.dumps(records))
    print(out)
    for cohort in (0,1):
        for b in BUDGETS:
            sets={arm:[r for r in records if (r["cohort"],r["budget"],r["arm"])==(cohort,b,arm)] for arm in plan["arms"]}
            print(cohort,b,{a:round(np.mean([r["agreement"] for r in rs]),4) for a,rs in sets.items() if rs},
                  "id hits",sum(r["choice"]==r["task"] for r in sets["blind"]) if cohort==0 else None)
if __name__=="__main__":
    run()
