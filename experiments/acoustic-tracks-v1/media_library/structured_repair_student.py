"""Fit rectified affine tent units by recovering their squared affine forms."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import distill_repair_functions as study


def train(x,y):
    a,b=x.T
    design=np.column_stack([a*a,b*b,np.ones(len(a)),2*a*b,2*a,2*b])
    rows=[]
    for output in y.T:
        active=output>0
        coeff,_,rank,_=np.linalg.lstsq(design[active],(1-output[active])**2,rcond=1e-12)
        if rank<6:
            rows.append(np.zeros(3))
            continue
        aa,bb,cc,ab,ac,bc=coeff
        values,vectors=np.linalg.eigh([[aa,ab,ac],[ab,bb,bc],[ac,bc,cc]])
        rows.append(vectors[:,-1]*np.sqrt(max(0,values[-1])))
    return np.array(rows)


def outputs(x,weights):
    values=x@weights[:,:2].T+weights[:,2]
    out=np.maximum(1-np.abs(values),0)
    return np.where(np.any(weights!=0,axis=1),out,0)


def run():
    out=Path(tempfile.mkdtemp(prefix='structured-repair-',dir=study.ROOT))
    plan=dict(archives=study.ARCHIVES,teaching_counts=[64,256,1024],seed=267186,
              assumption='per skill y=max(1-abs(ax+by+c),0), peak one; one head per teaching channel',
              solver='least squares on positive examples for squared affine coefficients followed by rank-one factorization; silence unsupported heads with rank below six',
              primary='24 anonymous recurring probes, all original tasks; compare 256-label structured student with exact library on identical evaluation episodes',
              test='independent 4096-coordinate numerical audit plus new 137x193 grids')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for i,source in enumerate(study.ARCHIVES):
        archive=study.ROOT/source
        with np.load(archive/'archive.npz') as f:
            shapes=f['shapes']
        rng=np.random.default_rng([plan['seed'],i])
        xy=rng.random((1024,2))
        y=study.src.prior.response(xy,shapes)
        audit=rng.random((4096,2))
        expected=study.src.prior.response(audit,shapes)
        original_seed=json.loads((archive/'protocol.json').read_text())['seed']
        task_rng=np.random.default_rng(original_seed)
        families=[study.src.sample(task_rng) for _ in range(48)]
        yy,xx=np.indices((137,193))
        test=np.column_stack([xx.ravel()/192,yy.ravel()/136])
        for n in plan['teaching_counts']:
            checkpoint=out/f'{source}-{n}.npy'
            np.save(checkpoint,train(xy[:n],y[:n]))
            weights=np.load(checkpoint)
            err=np.max(abs(outputs(audit,weights)-expected),axis=0)
            ft=outputs(test,weights)
            for task,shape in enumerate(families):
                e=np.random.default_rng([412984,i,task])
                study.src.sample(e)  # same novel-shape draw before recurring episode as the Fourier study
                pos,obs,truth=study.src.lesson(e,shape,24)
                beta,idx,amp=study.src.bg.fit(study.src.bg.basis(pos)[:,:3],outputs(pos,weights),obs,'joint-plane',None)
                pred=study.src.bg.basis(test)[:,:3]@beta
                if idx>=0:
                    pred+=amp*ft[:,idx]
                actual=np.rint(study.src.predict(test,truth)*192)
                changed=actual!=np.rint(study.src.predict(test,truth,False)*192)
                correct=np.rint(pred*192)==actual
                rows.append(dict(archive=source,task=task,budget=n,recovered=int(sum(err<1e-7)),
                                 total=len(shapes),full=float(correct.mean()),changed=float(correct[changed].mean())))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for n in plan['teaching_counts']:
        g=[r for r in rows if r['budget']==n]
        print(n,sum(r['recovered'] for r in g if r['task']==0),np.mean([r['changed'] for r in g]),np.mean([r['full'] for r in g]))


if __name__=='__main__':
    run()
