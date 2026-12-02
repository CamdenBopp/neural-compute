"""Fit one local correction to a routed coordinate network, then select by validation."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import image_axis_binding as binding


def tent(t, center, radius):
    return np.maximum(0, 1-abs(t-center)/radius)


def basis(xy, params):
    direction,knot,center,radius = params[:4]
    local_t = binding.project(xy,params[4] if len(params)==5 else direction)
    t = binding.project(xy,direction)
    return np.column_stack([t,np.ones(len(t)),np.maximum(0,t-knot),tent(local_t,center,radius)])


def repair(xy, labels, base, independent=False):
    direction,ch,h,_ = base
    knot = np.clip(-h[1]/h[0],0,1)
    t = binding.project(xy,direction)
    z = np.column_stack([t,np.ones(len(t)),np.maximum(0,t-knot)])
    target = labels[:,ch]
    # Project the candidate tents off the base span to rank by joint training SSE.
    residual = target-z@np.linalg.lstsq(z,target,rcond=1e-10)[0]
    centers,radii = np.meshgrid(np.linspace(.12,.88,77),[.025,.04,.06,.085,.12])
    centers,radii = centers.ravel(),radii.ravel()
    best_gain = -1
    directions = [direction, *np.linspace(0,1,9)] if independent else [direction]
    for axis in directions:
        tents = tent(binding.project(xy,axis)[:,None],centers,radii)
        tents -= z@np.linalg.lstsq(z,tents,rcond=1e-10)[0]
        energy = (tents**2).sum(axis=0)
        gain = (residual@tents)**2/np.maximum(energy,1e-12)
        idx = np.argmax(gain)
        if gain[idx] > best_gain:
            best_gain = gain[idx]
            p = np.array([direction,knot,centers[idx],radii[idx]] + ([axis] if independent else []))
    def fit(params):
        design = basis(xy,params)
        read = np.linalg.lstsq(design,target,rcond=1e-10)[0]
        return design@read-target,read
    # Optimize the four shape parameters while refitting all amplitudes exactly.
    for _ in range(35):
        err,_ = fit(p)
        jac = np.column_stack([(fit(p+delta)[0]-err)/1e-6 for delta in np.eye(len(p))*1e-6])
        step = np.linalg.lstsq(jac,-err,rcond=1e-7)[0]
        for scale in (1,.5,.25,.125,.0625):
            q = np.clip(p+scale*step,0,1)
            q[3] = np.clip(q[3],.01,.2)
            if np.linalg.norm(fit(q)[0]) < np.linalg.norm(err)*(1-1e-9):
                p=q
                break
        else:
            break
    return p,fit(p)[1]


def run(comparison=False, independent=False):
    out = Path(tempfile.mkdtemp(prefix="local-image-repair-",dir=binding.bank.ROOT))
    plan = dict(seed=816392,tasks=96,train=64,selection=32,reference_side=509,test_shape=[179,103],
                families=["plain","tent","smooth","cross-axis tent"],
                distortions="width uniform .025-.085, signed peak magnitude uniform .025-.075, center .25-.75",
                growth="one local triangular correction along learned base projection, jointly refit parameters",
                gate="choose repair when validation mean squared error on changed channel improves by >=1 reference pixel squared",
                primary="exact held-out source pixels, selected repair vs base, tent family; plain unnecessary growth")
    if comparison:
        plan.update(seed=178462, independent_correction_axis=independent,
                    comparison="matched fresh seed, 96 paired tasks per family, one correction either tied or independently routed")
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    grid = np.column_stack([np.ones(64),-np.linspace(.18,.82,64)])
    yy,xx = np.indices(plan['test_shape'])
    scale = np.array([xx.max(),yy.max()])
    test = np.column_stack([xx.ravel(),yy.ravel()])/scale
    rows=[]
    for task in range(plan['tasks']):
        rng=np.random.default_rng([plan['seed'],task])
        d,k,center,radius=rng.uniform([.1,.2,.25,.025],[.9,.8,.75,.085])
        channel=int(rng.integers(2))
        levels=binding.transfer.levels(rng)
        amp=rng.choice([-1,1])*rng.uniform(.025,.075)
        train,valid=np.split(rng.integers(509,size=(96,2))/508,[64])
        for family in plan['families']:
            def truth(x):
                t=binding.project(x,d)
                y=x.copy()
                y[:,channel]=np.interp(t,[0,k,1],levels)
                u=binding.project(x, (d+.5)%1) if family=='cross-axis tent' else t
                local=tent(u,center,radius)
                if family=='smooth':
                    local=.5-.5*np.cos(np.pi*local)
                if family!='plain':
                    y[:,channel]+=amp*local
                return np.clip(y,0,1)
            labels=np.rint(truth(train)*508)/508
            base=binding.tune(train,labels,binding.choose(train,labels,grid,np.linspace(0,1,5)))
            angle,ch,h,r=base
            params,read=repair(train,labels,base,independent)
            def predictions(x):
                base_y=binding.bank.predict(h[None],r[None],binding.project(x,angle))[0]
                return np.clip(np.stack([base_y,basis(x,params)@read]),0,1)
            validation=(predictions(valid)*508-np.rint(truth(valid)[:,ch]*508))**2
            gain=float(validation[0].mean()-validation[1].mean())
            scores=[]
            expected=np.rint(truth(test)*scale)
            for values in predictions(test):
                pred=test.copy()
                pred[:,ch]=values
                scores.append(float(np.mean(np.all(np.rint(pred*scale)==expected,axis=1))))
            rows.append(dict(task=task,family=family,expanded=gain>=1,gain=gain,base=scores[0],
                             repair=scores[1],selected=scores[int(gain>=1)],params=params.tolist(),read=read.tolist(),
                             channel=ch,base_direction=float(angle),base_hidden=h.tolist(),base_readout=r.tolist()))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for family in plan['families']:
        group=[r for r in rows if r['family']==family]
        print(family,sum(r['expanded'] for r in group),[round(np.mean([r[k] for r in group]),5) for k in ['base','repair','selected']])


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--compare-directions', action='store_true')
    if parser.parse_args().compare_directions:
        for free in (False, True):
            run(True,free)
    else:
        run()
