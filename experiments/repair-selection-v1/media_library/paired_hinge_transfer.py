"""Is it the correspondence between visual and audio skills that helps?"""
import hashlib
import json
import tempfile
from pathlib import Path
import numpy as np
from . import audio_hinge_adaptation as audio

learn=audio.learn


def learn_visual(knot,seed):
    rng=np.random.default_rng(seed)
    pairs=[]
    for h,w in [(11,83),(13,109),(17,151)]:
        a=rng.integers(0,256,(h,w,3),dtype='uint8')
        path=np.interp(np.linspace(0,1,w),[0,knot,1],[.88,.09,.74])
        pairs.append((a,a[:,np.rint(path*(w-1)).astype(int)]))
    x,y=learn.matches(pairs)
    hidden,readout,_=min([learn.fit(x,y,1,rng) for _ in range(6)],key=lambda t:t[2])
    return hidden,readout


def run():
    out=Path(tempfile.mkdtemp(prefix="paired-modal-",dir=audio.transfer.study.OUT))
    rng=np.random.default_rng(640127)
    n=48
    anchors=rng.uniform(.18,.82,n)
    perm=rng.permutation(n)
    partner=np.empty(n,dtype=int)
    partner[perm]=np.roll(perm,1)
    plan=dict(anchors=anchors.tolist(),partner=partner.tolist(),seeds=list(range(5201,5201+n)),probe_length=4093,
              amounts=[4,8,16],test_lengths=[503,1009,2003],
              visual="3 paired images per family; fitted one-ReLU horizontal spatial features, 6 initializations",
              audio="independently sampled endpoint and bend values; shared true knot and supplied family key",
              primary="mean test correspondence paired-minus-permuted visual features, four audio samples",
              contrasts=["aligned","permuted","midpoint","known-knot","audio-grid","permuted_then_tuned","aligned_then_tuned"],
              scope="alignment given to learner; exact sample correspondence extracted through unique-valued audio probes")
    (out/"protocol.json").write_text(json.dumps(plan,indent=2))
    bank=[]
    for i,knot in enumerate(anchors):
        h,r=learn_visual(knot,i+3709)
        np.savez(out/f"visual-{i}.npz",hidden=h,readout=r)
        with np.load(out/f"visual-{i}.npz") as w:
            bank.append(w["hidden"][[0,2]])
    rows=[]
    for i,knot in enumerate(anchors):
        rng=np.random.default_rng(plan["seeds"][i])
        levels=rng.uniform([.60,.03,.60],[.95,.35,.95])
        def truth(t):
            return np.interp(t,[0,knot,1],levels)
        size=plan["probe_length"]
        pcm=rng.choice(31000,size,replace=False).astype('int16')
        inverse={v:k for k,v in enumerate(pcm)}
        positions=rng.permutation(size)
        for budget in plan["amounts"]:
            u=positions[:budget]/(size-1)
            x=np.column_stack([u,np.ones(budget)])
            observed=pcm[np.rint(truth(u)*(size-1)).astype(int)]
            y=np.array([inverse[v]/(size-1) for v in observed])[:,None]
            models={}
            for tag,h in [("aligned",bank[i]),("permuted",bank[partner[i]]),("midpoint",np.array([[1],[-.5]])),
                          ("known-knot",np.array([[1],[-knot]]))]:
                z=learn.design(x,h)
                models[tag]=(h,np.linalg.lstsq(z,y,rcond=1e-10)[0])
                if tag in ("aligned","permuted"):
                    models[tag+"_then_tuned"]=audio.optimize(x,y,h)
            best=float("inf")
            for g in sorted(np.linspace(.05,.95,181),key=lambda v:abs(v-.5)):
                h=np.array([[1.],[-g]])
                z=learn.design(x,h)
                r=np.linalg.lstsq(z,y,rcond=1e-10)[0]
                err=np.mean((z@r-y)**2)
                if err<best-1e-16:
                    best=err
                    models["audio-grid"]=(h,r)
            for tag,(h,r) in models.items():
                agreement=[]
                for length in plan["test_lengths"]:
                    t=np.linspace(0,1,length)
                    v=(learn.design(np.column_stack([t,np.ones(length)]),h)@r).ravel()
                    ix=np.rint(v*(length-1)).clip(0,length-1)
                    agreement.append(float(np.mean(ix==np.rint(truth(t)*(length-1)))))
                rows.append(dict(task=i,budget=budget,arm=tag,agreement=agreement))
    (out/"results.json").write_text(json.dumps(rows))
    print(out)
    for budget in plan["amounts"]:
        scores={a:np.array([np.mean(r["agreement"]) for r in rows if r["budget"]==budget and r["arm"]==a]) for a in plan["contrasts"]}
        diff=scores["aligned"]-scores["permuted"]
        indices=np.random.default_rng(451).integers(n,size=(2000,n))
        print(budget,{a:float(np.round(v.mean(),4)) for a,v in scores.items()}, "wins",int((diff>0).sum()),
              "paired conditional bootstrap",np.quantile(diff[indices].mean(1),[.025,.975]))
if __name__=="__main__":
    run()
