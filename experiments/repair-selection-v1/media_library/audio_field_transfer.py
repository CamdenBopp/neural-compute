"""Frozen visual coordinate networks as candidate time transformations of PCM."""
import hashlib
import itertools
import json
import tempfile
import wave
from pathlib import Path

import numpy as np
from . import growing_coordinates as learn
from . import growing_study as study

CHECKPOINTS=study.OUT/"trial-0eb97s9n"
TESTS=(31,64,251,1024,8191)
BUDGETS=(2,4,8,16)
SEEDS=(311,881,1471)


def teacher(waveform,word):
    v=waveform
    for op in word:
        if op=="R":
            v=v[::-1]
        elif op=="F":
            v=v[np.abs(2*np.arange(len(v))-(len(v)-1))]
        elif op=="S":
            v=np.roll(v,1)
        elif op=="N":
            v=-v
        else:
            raise ValueError(op)
    return v


def wave_grid(n,axis):
    x=np.zeros((n,3))
    x[:,axis]=np.linspace(0,1,n)
    x[:,2]=1
    return x


def field_index(model,n,axis):
    h,r=model
    t=learn.design(wave_grid(n,axis),h)@r
    return np.rint(t[:,axis]*(n-1)).astype(int).clip(0,n-1)


def load_fields(seed):
    fields=[]
    for key in ("flip","fold"):
        with np.load(CHECKPOINTS/f"{key}-{seed}.npz") as w:
            fields.append((w["hidden"],w["readout"]))
    return fields


def index_for(fields,path,n):
    idx=np.arange(n)
    for model,axis in path:
        idx=idx[field_index(fields[model],n,axis)]
    return idx


def words(alphabet,max_len):
    return (w for k in range(max_len+1) for w in itertools.product(alphabet,repeat=k))


def unique(candidates,fn):
    # Equivalence is estimated on a separate mixed-parity grid before probing.
    keep={}
    for c in candidates:
        key=tuple(fn(c,n).tobytes() for n in (37,40))
        keep.setdefault(key,c)
    return list(keep.values())


def audio_fit(x,source,train_size,seed):
    # Same source correspondences inferred from distinct PCM values for all arms.
    X=wave_grid(train_size,0)[x]
    Y=np.column_stack([source/(train_size-1),np.zeros(len(x))])
    rng=np.random.default_rng(seed)
    for width in (0,1,2,4,8):
        h,r,_=min((learn.fit(X,Y,width,rng) for _ in range(3 if width else 1)),key=lambda v:v[2])
        if np.array_equal(field_index((h,r),train_size,0)[x],source):
            return h,r
    return None


def main():
    out=Path(tempfile.mkdtemp(prefix="audio-transfer-",dir=study.OUT))
    tasks=unique(("".join(w) for w in words("RF",3)),lambda w,n:teacher(np.arange(n),w))
    tasks+=["S","N"]
    spec=dict(tasks=tasks,budgets=BUDGETS,checkpoint_seeds=SEEDS,test_lengths=TESTS,
              probe_length=127,verification_length=202,replicates=12,
              candidates="two blind axis bindings per visual model, depth <=3, equivalence-merge on lengths 37 and 40",
              choice="first shortest compatible candidate, one attempt, one independent verification; no feedback or retry",
              controls=["direct visual modules only","audio-only ReLU fit","frozen visual readouts exchanged between time and unused axis"],
              primary="all five unseen lengths exact after verification; shift and negation must abstain",
              source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for seed in SEEDS for key in ("fold","flip")
                             for p in [CHECKPOINTS/f"{key}-{seed}.npz"]})
    (out/"protocol.json").write_text(json.dumps(spec,indent=2))
    rows=[]
    for seed in SEEDS:
        fields=load_fields(seed)
        # Both axes are tried by the search; the hand-specified adapter only defines time as a 1-D grid.
        bindings=list(itertools.product(range(2),range(2)))
        paths=unique(words(bindings,3),lambda w,n:index_for(fields,w,n))
        allpaths={w:{n:index_for(fields,w,n) for n in (127,202,*TESTS)} for w in paths}
        lengths={n:np.arange(n) for n in TESTS}
        for rep in range(12):
            rng=np.random.default_rng(59000+rep)
            wav=rng.choice(30000,127,replace=False).astype(np.int16)+1
            check=rng.choice(30000,202,replace=False).astype(np.int16)+1
            positions=rng.permutation(len(wav))
            for task in tasks:
                target=teacher(wav,task)
                for budget in BUDGETS:
                    x=positions[:budget]
                    sources={v:i for i,v in enumerate(wav)}
                    known=all(v in sources for v in target[x])
                    for arm in ("composed","direct","wrong-axis","audio-fit"):
                        chosen=None
                        if arm=="audio-fit":
                            if known:
                                fitted=audio_fit(x,np.array([sources[v] for v in target[x]]),len(wav),seed)
                                if fitted is not None:
                                    chosen={n:field_index(fitted,n,0) for n in (202,*TESTS)}
                        else:
                            candidates=[w for w in paths if (arm!="direct" or len(w)<=1)]
                            for w in candidates:
                                look=allpaths[w] if arm!="wrong-axis" else {n:index_for(fields,tuple((k,1-a) for k,a in w),n) for n in (127,202,*TESTS)}
                                if np.array_equal(wav[look[127][x]],target[x]):
                                    chosen=look
                                    break
                        accepted=chosen is not None and np.array_equal(check[chosen[202]],teacher(check,task))
                        exact=bool(accepted and all(np.array_equal(lengths[n][chosen[n]],teacher(lengths[n],task)) for n in TESTS))
                        rows.append(dict(seed=seed,rep=rep,task=task,budget=budget,arm=arm,accepted=bool(accepted),exact=exact))
        print("Finished checkpoint seed",seed,flush=True)
    (out/"results.json").write_text(json.dumps(rows))
    summary={}
    for budget in BUDGETS:
        summary[budget]={}
        for arm in ("composed","direct","audio-fit","wrong-axis"):
            selected=[r for r in rows if r["budget"]==budget and r["arm"]==arm]
            pos=[r for r in selected if r["task"] not in ("S","N")]
            neg=[r for r in selected if r["task"] in ("S","N")]
            summary[budget][arm]=dict(passed=sum(r["exact"] for r in pos),trials=len(pos),false_accepts=sum(r["accepted"] for r in neg),negative_trials=len(neg))
    (out/"summary.json").write_text(json.dumps(summary,indent=2))
    with wave.open(str(study.photos.PROJECT/"reply.wav"),"rb") as f:
        assert f.getnchannels()==1 and f.getsampwidth()==2
        speech=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2")
        rate=f.getframerate()
    fold=index_for(load_fields(311),((1,0),),len(speech))
    rendered=speech[fold]
    assert np.array_equal(rendered,teacher(speech,"F"))
    with wave.open(str(out/"speech-before-after.wav"),"wb") as f:
        f.setparams((1,2,rate,0,"NONE","not compressed"))
        f.writeframes(np.concatenate([speech,np.zeros(rate//2,dtype="<i2"),rendered]).astype("<i2").tobytes())
    print(out, tasks,summary[8])

if __name__=="__main__":
    main()
