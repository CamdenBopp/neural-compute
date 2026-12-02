"""Can sparse examples jointly identify a background warp and a stored local repair?"""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import repair_library_transfer as prior

SEED = 863159


def basis(xy):
    x,y=(xy-.5).T
    return np.column_stack([np.ones(len(x)),x,y,x*y])


def robust(x,y):
    beta=np.linalg.lstsq(x,y,rcond=None)[0]
    for _ in range(20):
        error=abs(y-x@beta)
        weight=np.sqrt(np.minimum(1,(1/508)/np.maximum(error,1e-12)))
        update=np.linalg.lstsq(x*weight[:,None],y*weight,rcond=None)[0]
        if np.max(abs(update-beta))<1e-9:
            break
        beta=update
    return beta


def fit(x,f,y,mode,true_beta):
    if mode=='supplied':
        base=true_beta.copy()
    elif mode in ('robust','background'):
        base=robust(x,y)
    else:
        base=np.linalg.lstsq(x,y,rcond=None)[0]
    if mode=='background':
        return base,-1,0.
    residual=y-x@base
    if mode.startswith('joint'):
        # Removing the component explained by x yields the joint least-squares
        # objective for each candidate, including the bounded amplitude.
        candidates=f-x@np.linalg.lstsq(x,f,rcond=None)[0]
    else:
        candidates=f
    idx,amp=prior.choose(candidates,residual)
    if idx>=0 and mode.startswith('joint'):
        base=np.linalg.lstsq(x,y-f[:,idx]*amp,rcond=None)[0]
    return base,idx,amp


def run(diagnostic=False, retention_seed=None, rounding=False):
    out=Path(tempfile.mkdtemp(prefix='unknown-background-',dir=prior.ROOT))
    plan=dict(seed=SEED,tasks=96,source=prior.SOURCE.name,budgets=[12,24,48],
              backgrounds=['plane','bilinear'],cohorts=['recurring','novel','plain'],
              arms=['supplied','background','sequential','robust','joint-plane','joint-bilinear'],
              measurements='two-thirds fitting, remainder independent validation; same fit and validation indices per arm',
              gate='apply repair if validation SSE on source columns falls by more than one squared reference pixel vs separate base-only fit',
              primary='24 observations, recurring on planes: changed-pixel agreement joint vs sequential and supplied',
              test_shape=[137,193])
    if diagnostic:
        plan.update(seed=507138,arms=['supplied','joint-plane','joint-bilinear'],
                    gates=['original','component'],primary='novel repair applications, component-specific and original validation compared on same fit; recurring changed-region cost')
    if retention_seed is not None:
        plan.update(seed=retention_seed,arms=['joint-plane','joint-bilinear'],
                    gates=['original','component','always-retain','select-retain','select-robust'],
                    primary='whole-grid agreement after rejection at 24 observations on recurring plane tasks; identical component acceptance for all retention arms',
                    fallback='revert to plain OLS; always keep joint background; select between those by validation SSE; also allow Huber background',
                    selection='lowest validation SSE, ties favor original background')
    if rounding:
        plan.update(gates=['component','always-retain','rounding-retain'],
                    primary='keep revised coefficients after component rejection only if original OLS max training residual exceeds one reference pixel; plain vs distorted backgrounds',
                    arms=['joint-plane','joint-bilinear'])
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    archive=[r for r in json.loads((prior.SOURCE/'results.json').read_text()) if r['expanded'] and r['family']=='cross-axis tent']
    library=np.array([r['params'][2:5] for r in archive])
    yy,xx=np.indices(plan['test_shape'])
    test=np.column_stack([xx.ravel()/192,yy.ravel()/136])
    xt=basis(test)
    ft=prior.response(test,library)
    rows=[]
    for task in range(96):
        rng=np.random.default_rng([plan['seed'],task])
        pool=rng.choice(509**2,48,replace=False)
        xy=np.column_stack([pool%509,pool//509])/508
        x=basis(xy)
        f=prior.response(xy,library)
        truth_beta=rng.uniform([.4,-.15,-.15,.08],[.6,.15,.15,.20])
        truth_beta[3]*=rng.choice([-1,1])
        d,_,c,w=np.random.default_rng([178462,task]).uniform([.1,.2,.25,.025],[.9,.8,.75,.085])
        shared=np.array([[c,w,(d+.5)%1]])
        novel=rng.uniform([.25,.025,.1],[.75,.085,.9],(1,3))
        novel[:,2]=(novel[:,2]+.5)%1
        strength=rng.uniform(.025,.075)*rng.choice([-1,1])
        for kind in plan['backgrounds']:
            beta=truth_beta.copy()
            if kind=='plane':
                beta[3]=0
            for cohort in plan['cohorts']:
                shape=shared if cohort=='recurring' else novel
                amp=0 if cohort=='plain' else strength
                obs=np.rint((x@beta+amp*prior.response(xy,shape)[:,0])*508)/508
                reference=np.rint((xt@beta+amp*prior.response(test,shape)[:,0])*192)
                changed=np.rint(xt@beta*192)!=reference
                for budget in plan['budgets']:
                    m=2*budget//3
                    val=slice(m,budget)
                    for mode in plan['arms']:
                        n=4 if mode in ('supplied','joint-bilinear') else 3
                        design=x[:,:n]
                        plain=beta[:n] if mode=='supplied' else robust(design[:m],obs[:m]) if mode in ('background','robust') else np.linalg.lstsq(design[:m],obs[:m],rcond=None)[0]
                        params,idx,a=fit(design[:m],f[:m],obs[:m],mode,beta[:n])
                        robust_coef = robust(design[:m],obs[:m]) if retention_seed is not None else None
                        for gate in plan.get('gates',['original']):
                            selected,coef,weight=idx,params,a
                            fallback='none'
                            if idx>=0:
                                err=(design[val]@params+f[val,idx]*a-obs[val])*508
                                base_err=(design[val]@plain-obs[val])*508
                                alone=(design[val]@params-obs[val])*508
                                gain=base_err@base_err-err@err
                                if gate!='original':
                                    gain=min(gain,alone@alone-err@err)
                                if gain<=1:
                                    coef,selected,weight=plain,-1,0.
                                    fallback='plain'
                                    if gate=='always-retain' or (gate=='rounding-retain' and
                                            np.max(abs(design[:m]@plain-obs[:m]))*508>1):
                                        coef,fallback=params,'revised'
                                    if gate in ('select-retain','select-robust'):
                                        options=[('plain',plain),('revised',params)]
                                        if gate=='select-robust':
                                            options.append(('robust',robust_coef))
                                        fallback,coef=min(options,key=lambda pair:
                                            np.sum((design[val]@pair[1]-obs[val])**2))
                            pred=xt[:,:n]@coef
                            if selected>=0:
                                pred+=ft[:,selected]*weight
                            exact=np.rint(pred*192)==reference
                            rows.append(dict(task=task,background=kind,cohort=cohort,budget=budget,arm=mode,
                                             gate=gate,fallback=fallback,accepted=selected>=0,full=float(exact.mean()),
                                             changed=float(exact[changed].mean()) if changed.any() else None))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for kind in plan['backgrounds']:
        for mode in plan['arms']:
            group=[r for r in rows if (r['background'],r['arm'],r['budget'],r['gate'])==(kind,mode,24,plan.get('gates',['original'])[-1])]
            rec=[r for r in group if r['cohort']=='recurring']
            print(kind,mode,round(np.mean([r['full'] for r in rec]),4),round(np.mean([r['changed'] for r in rec]),4),
                  [sum(r['accepted'] for r in group if r['cohort']==c) for c in plan['cohorts']])


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--component-check',action='store_true')
    parser.add_argument('--retention-seed',type=int)
    parser.add_argument('--rounding',action='store_true')
    args=parser.parse_args()
    run(args.component_check,args.retention_seed,args.rounding)
