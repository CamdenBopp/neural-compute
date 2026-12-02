"""Blind retrieval from ordinary PCM with possible capture gain and bounded error."""
import json
import tempfile
import wave
from pathlib import Path
import numpy as np
from . import audio_field_transfer as tr

N=4093
BUDGETS=(1,2,4,8)


def recordings():
    base=tr.study.photos.PROJECT/"artifacts/source_filter"
    return sorted(p for collection in ("lj-limited-1","human-commands-1")
                  for p in (base/collection/"recordings").rglob("*.wav"))


def signal(path):
    with wave.open(str(path),"rb") as w:
        assert w.getsampwidth()==2 and w.getnchannels()==1
        return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)


def retrieve(hyp,obs,order,policy,tol):
    lo=np.full(len(hyp),.70); hi=np.full(len(hyp),1.30)
    used=np.zeros(hyp.shape[1],bool)
    trace=[]
    for step in range(8):
        alive=np.flatnonzero(lo<=hi)
        if policy=="separate" and len(alive)>1:
            a=hyp[alive]*lo[alive,None]
            b=hyp[alive]*hi[alive,None]
            lower=np.minimum(a,b)-tol
            upper=np.maximum(a,b)+tol
            # Count disjoint candidate response intervals, then favor larger separations.
            p,q=np.triu_indices(len(alive),1)
            gap=np.maximum(lower[p]-upper[q],lower[q]-upper[p])
            value=(gap>0).sum(0)+np.minimum(np.maximum(gap,0),1000).mean(0)/1001
            idx=int(np.argmax(np.where(used,-1,value)))
        else:
            idx=next(i for i in order if not used[i])
        used[idx]=True
        source=hyp[:,idx]
        val=obs[idx]
        nz=source!=0
        a=(val-tol)/np.where(nz,source,1)
        b=(val+tol)/np.where(nz,source,1)
        lo[nz]=np.maximum(lo[nz],np.minimum(a,b)[nz])
        hi[nz]=np.minimum(hi[nz],np.maximum(a,b)[nz])
        hi[(~nz)&(abs(val)>tol)]=-1
        ids=np.flatnonzero(lo<=hi)
        trace.append({"index":int(idx),"survivors":ids.tolist()})
    return trace


def run():
    out=Path(tempfile.mkdtemp(prefix="speech-probes-",dir=tr.study.OUT))
    paths=recordings()
    plan=dict(source_files=[str(p.relative_to(tr.study.photos.PROJECT)) for p in paths],seed=72016,
              bank="existing image-trained modules, seed 311, both axes, depth <=3, duplicate signatures removed",
              inputs=["unique PCM","random contiguous human speech crop","same crop quantized to 8-bit signed PCM","silence"],
              tasks="all distinct in-grammar functions plus unseen one-sample rotation and sign inversion",
              capture="unknown constant gain in [.7,1.3] and uniform noise up to 16 PCM units; float measurement, no clipping",
              gate="accept only unique feasible candidate; compare transformation to independent full-index oracle on disjoint lengths",
              budgets=BUDGETS,primary="4 probes on speech: adaptive vs uniform correct accept and out-of-bank false accept")
    (out/"protocol.json").write_text(json.dumps(plan,indent=2))
    fields=tr.load_fields(311)
    import itertools
    candidates=tr.unique(tr.words(list(itertools.product(range(2),range(2))),3),lambda w,n:tr.index_for(fields,w,n))
    tasks=tr.unique(("".join(w) for w in tr.words("RF",3)),lambda w,n:tr.teacher(np.arange(n),w))
    tasks+=["S","N"]
    maps=np.array([tr.index_for(fields,w,N) for w in candidates])
    correct={task:[i for i,w in enumerate(candidates)
                   if all(np.array_equal(tr.index_for(fields,w,n),tr.teacher(np.arange(n),task)) for n in (503,1024,8191))]
             for task in tasks}
    rows=[]
    for fi,path in enumerate(paths):
        rng=np.random.default_rng(72016+fi)
        pcm=signal(path)
        start=rng.integers(len(pcm)-N+1)
        cut=pcm[start:start+N]
        for mode,v in [("unique",rng.choice(50000,N,replace=False).astype(float)-25000),
                       ("speech",cut),("quantized",np.rint(cut/256)*256),("silence",np.zeros(N))]:
            hypoth=v[maps]
            for task in tasks:
                gain=rng.uniform(.7,1.3)
                obs=gain*tr.teacher(v,task)+rng.uniform(-16,16,N)
                order=rng.permutation(N)
                for policy in ("random","separate"):
                    trace=retrieve(hypoth,obs,order,policy,16)
                    for b in BUDGETS:
                        survivors=trace[b-1]["survivors"]
                        accepted=len(survivors)==1
                        rows.append(dict(file=fi,offset=int(start),mode=mode,task=task,budget=b,policy=policy,
                                         in_bank=bool(correct[task]),accepted=accepted,feasible=len(survivors),
                                         correct=accepted and survivors[0] in correct[task],
                                         probes=[r["index"] for r in trace[:b]]))
    (out/"results.json").write_text(json.dumps(rows))
    print(out)
    for mode in ["unique","speech","quantized","silence"]:
        for policy in ("random","separate"):
            group=[r for r in rows if (r["mode"],r["policy"],r["budget"])==(mode,policy,4)]
            pos=[r for r in group if r["in_bank"]]
            neg=[r for r in group if not r["in_bank"]]
            print(mode,policy,sum(r["correct"] for r in pos),len(pos),sum(r["accepted"] for r in neg),len(neg))

if __name__=="__main__":
    run()
