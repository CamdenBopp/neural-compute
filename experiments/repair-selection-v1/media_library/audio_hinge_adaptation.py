"""Few-shot adaptation of an image-trained hinge to novel continuous audio warps."""
import json
import tempfile
from pathlib import Path
import wave
import numpy as np
from . import audio_field_transfer as transfer
from . import growing_coordinates as learn


def optimize(x,y,h):
    # Optimize an initialized hidden unit in the effective 1-D subspace. The
    # best residual split can be fitted independently by a task-specific baseline.
    h=h.copy()
    for _ in range(40):
        z=learn.design(x,h)
        r=np.linalg.lstsq(z,y,rcond=1e-10)[0]
        residual=y-z@r
        mse=np.mean(residual**2)
        j=x*((x@h)>0)*r[-1,0]
        j-=z@np.linalg.lstsq(z,j,rcond=1e-10)[0]
        step=np.linalg.lstsq(j,residual,rcond=1e-8)[0]
        if np.linalg.norm(step)>100 or mse<1e-16:
            break
        for scale in (1,.5,.25,.125,.0625):
            trial=h+scale*step
            v=learn.design(x,trial)
            if np.mean((v@np.linalg.lstsq(v,y,rcond=1e-10)[0]-y)**2)<mse*(1-1e-10):
                h=trial
                break
        else:
            break
    z=learn.design(x,h)
    return h,np.linalg.lstsq(z,y,rcond=1e-10)[0]


def main():
    out=Path(tempfile.mkdtemp(prefix="audio-adapt-",dir=transfer.study.OUT))
    rng=np.random.default_rng(18823)
    tasks=[]
    for knot in (.2,.35,.5,.65,.8):
        for i in range(16):
            # Source positions remain inside the buffer; independently sample
            # both endpoints and the value at the bend for each novel warp.
            levels=[rng.uniform(.61,.97),rng.uniform(.03,.36),rng.uniform(.58,.95)]
            tasks.append(dict(knot=knot,levels=levels,seed=int(rng.integers(2**30))))
    plan=dict(tasks=tasks,budgets=[4,8,16,32],probe_length=4093,test_lengths=[503,1009,2003],
              audio_trials="one unique PCM calibration sequence per task, sparse paired amplitudes; nearest sample",
              primary="mean exact source-index rate over new lengths, averaging each unique task equally",
              controls=["raw_visual","fixed_visual","fixed_midpoint","fixed_random","tuned_visual","tuned_random","grid_search"],
              fitting="all learned readouts use identical audio data; paired initializations for fixed/tuned arms",
              visual="one hidden unit from seed 311; time bound to x, y=0; matched native midpoint hinge")
    (out/"protocol.json").write_text(json.dumps(plan,indent=2))
    visual_h,visual_r=transfer.load_fields(311)[1]
    # Drop the unused coordinate for fair effective parameter counts.
    h_vis=visual_h[[0,2]]
    r_vis=visual_r[[0,2,3],:1]
    n=plan["probe_length"]
    test=plan["test_lengths"]
    records=[]
    with wave.open(str(transfer.study.photos.PROJECT/"reply.wav"),"rb") as f:
        voice=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(float)/32768
    for t in tasks:
        knot=t["knot"]
        rng=np.random.default_rng(t["seed"])
        source=rng.choice(31000,n,replace=False).astype(np.int16)
        reverse={v:i for i,v in enumerate(source)}
        perm=rng.permutation(n)
        rand_h=np.array([[1.],[-rng.uniform(.05,.95)]])
        def target(points):
            return np.interp(points,[0,knot,1],t["levels"])
        for budget in plan["budgets"]:
            positions=perm[:budget]
            x=np.column_stack([positions/(n-1),np.ones(budget)])
            observed=source[np.rint(target(x[:,0])*(n-1)).astype(int)]
            y=np.array([reverse[v]/(n-1) for v in observed])[:,None]
            models={"raw_visual":(h_vis,r_vis)}
            for k,h in [("visual",h_vis),("midpoint",np.array([[1.],[-.5]])),("random",rand_h)]:
                z=learn.design(x,h)
                models["fixed_"+k]=(h,np.linalg.lstsq(z,y,rcond=1e-10)[0])
                if k!="midpoint":
                    models["tuned_"+k]=optimize(x,y,h)
            # Wider search baseline: explicit 1-D knot scan. Break ties in
            # favor of the midpoint; cost reported separately from network fits.
            grid=sorted(np.linspace(.05,.95,181),key=lambda g:abs(g-.5))
            best=float("inf")
            for g in grid:
                h=np.array([[1.],[-g]])
                z=learn.design(x,h)
                r=np.linalg.lstsq(z,y,rcond=1e-10)[0]
                loss=np.mean((z@r-y)**2)
                if loss<best-1e-16:
                    models["grid_search"]=(h,r)
                    best=loss
            for arm,(h,r) in models.items():
                exact=[]
                for size in test:
                    u=np.linspace(0,1,size)
                    pred=(learn.design(np.column_stack((u,np.ones(size))),h)@r).ravel()
                    ix=np.rint(pred*(size-1)).astype(int).clip(0,size-1)
                    ix_real=np.rint(target(u)*(size-1)).astype(int)
                    exact.append(float(np.mean(ix==ix_real)))
                u=np.linspace(0,1,len(voice))
                pred=(learn.design(np.column_stack((u,np.ones(len(u)))),h)@r).ravel()
                actual=np.rint(target(u)*(len(u)-1)).astype(int)
                chosen=np.rint(pred*(len(u)-1)).astype(int).clip(0,len(u)-1)
                records.append(dict(seed=t["seed"],knot=knot,budget=budget,arm=arm,exact=exact,
                                    speech_mse=float(np.mean((voice[chosen]-voice[actual])**2))))
    (out/"results.json").write_text(json.dumps(records))
    print(out)
    for budget in (4,8,16,32):
        for group in ["midpoint","shifted"]:
            picked=[r for r in records if r["budget"]==budget and ((r["knot"]==.5)==(group=="midpoint"))]
            print(budget,group,{arm:round(np.mean([r["exact"] for r in picked if r["arm"]==arm]),3)
                                for arm in plan["controls"]})
if __name__=="__main__":
    main()
