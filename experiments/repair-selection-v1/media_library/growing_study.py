"""Prospective, blinded paired-image experiment in adaptive spatial computation."""
import json
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from . import growing_coordinates as learner
from . import photo_renderer as photos

TASKS=("flip","fold","sort","doublefold","gated")
SEEDS=(311,881,1471)
TRAIN=(9,13,17)
VALID=(19,23)
TEST=(24,33,48,65,96)
OUT=photos.OUT.parent/"growing-coordinates"

def oracle(a,task):
    y,x=np.indices(a.shape[:2])
    limit=len(a)-1
    if task=="flip":
        return a[:,::-1]
    if task=="fold":
        return a[y,abs(2*x-limit)]
    if task=="sort":
        return a[np.maximum(y,x),np.minimum(y,x)]
    if task=="doublefold":
        return a[abs(2*y-limit),abs(2*x-limit)]
    return a[:,::-1] if a[0,0,0]>127 else a[::-1]

def examples(sizes,seed,task):
    rng=np.random.default_rng(seed)
    pairs=[]
    for i,n in enumerate(sizes):
        a=rng.integers(256,size=(n,n,3),dtype='uint8')
        a[0,0,0]=255*(i%2)
        pairs.append((a,oracle(a,task)))
    return pairs

def main():
    OUT.mkdir(exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="trial-",dir=OUT))
    spec=dict(tasks=TASKS,seeds=SEEDS,train=TRAIN,verify=VALID,test=TEST,widths=[0,1,2,4],
              restarts=3,accept="all independent verification pixels exact",primary="exact unseen images",
              control="affine only",negative="input-dependent flip",restart="reload npz for scoring")
    (run/"protocol.json").write_text(json.dumps(spec,indent=2))
    print(run,flush=True)
    results=[]
    for task in TASKS:
        for seed in SEEDS:
            tr=examples(TRAIN,seed,task)
            va=examples(VALID,seed+100000,task)
            te=examples(TEST,seed+200000,task)
            x,y=learner.matches(tr)
            h,r,_=learner.fit(x,y,0,np.random.default_rng(seed))
            baseline=sum(np.array_equal(learner.apply(a,h,r),b) for a,b in te)
            model,history=learner.acquire(tr,va,seed)
            row=dict(task=task,seed=seed,affine_exact=baseline,history=history,selected=None,exact=0)
            if model:
                f=run/f"{task}-{seed}.npz"
                np.savez(f,hidden=model[0],readout=model[1])
                with np.load(f) as weights:
                    h,r=weights["hidden"],weights["readout"]
                row.update(selected=h.shape[1],exact=sum(np.array_equal(learner.apply(a,h,r),b) for a,b in te))
            results.append(row)
            (run/"results.json").write_text(json.dumps(results,indent=2))
            print(task,seed,row["selected"],row["exact"],flush=True)
    # Fixed real-image check using independent library-photo sources at 48px.
    from .test_visual_curriculum import panels
    real=[np.asarray(im) for _,im in panels()]
    for row in results:
        if row["selected"] is not None:
            with np.load(run/f"{row['task']}-{row['seed']}.npz") as w:
                h,r=w["hidden"],w["readout"]
            row["real_exact"]=sum(np.array_equal(learner.apply(a,h,r),oracle(a,row['task'])) for a in real)
            row["real_count"]=len(real)
    (run/"results.json").write_text(json.dumps(results,indent=2))

if __name__=="__main__":
    main()
