"""Distill archived repair responses into shared Fourier features using numerical supervision."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np

from . import empty_repair_library as src

ROOT=src.prior.ROOT
ARCHIVES=('empty-library-wewyertr','empty-library-12909p0y','empty-library-92n1vlk_')


def outputs(x,weights):
    phase=(x-.5)@weights['freq']
    return np.concatenate([np.cos(phase),np.sin(phase)],axis=1)@weights['read']+weights['bias']


def train(path,archive,seed):
    import mlx.core as mx
    xy_rng=np.random.default_rng(seed)
    with np.load(archive/'archive.npz') as f:
        shapes=f['shapes']
    # Identical random features, minibatches and Adam updates in both arms.
    f0=xy_rng.normal(size=(2,96))*np.geomspace(2.,90.,96)
    init=[mx.array(f0,dtype=mx.float32),mx.zeros((192,len(shapes))),mx.zeros(len(shapes))]
    def objective(params,x,y):
        freq,read,bias=params
        ph=(x-.5)@freq
        pred=mx.concatenate([mx.cos(ph),mx.sin(ph)],axis=1)@read+bias
        return mx.mean((pred-y)**2)
    grad=mx.value_and_grad(objective)
    for name in ['fixed','learned']:
        rng=np.random.default_rng([seed,243])
        params=init.copy()
        mean=[mx.zeros_like(p) for p in params]
        var=[mx.zeros_like(p) for p in params]
        for step in range(1,1501):
            x=rng.random((256,2)).astype('float32')
            y=src.prior.response(x,shapes).astype('float32')
            _,gs=grad(params,mx.array(x),mx.array(y))
            for i,g in enumerate(gs):
                if i==0 and name=='fixed':
                    continue
                mean[i]=.9*mean[i]+.1*g
                var[i]=.999*var[i]+.001*g*g
                rate=(.012 if i==0 else .002)*(.3 if step>1100 else 1)
                params[i]=params[i]-rate*(mean[i]/(1-.9**step))/(mx.sqrt(var[i]/(1-.999**step))+1e-8)
            mx.eval(params,mean,var)
        np.savez(path/f'{archive.name}-{name}.npz',**dict(zip(('freq','read','bias'),map(np.asarray,params))))


def evaluate(path):
    rows=[]
    for i,source in enumerate(ARCHIVES):
        archive=ROOT/source
        seed=json.loads((archive/'protocol.json').read_text())['seed']
        rng=np.random.default_rng(seed)
        families=[src.sample(rng) for _ in range(48)]
        with np.load(archive/'archive.npz') as f:
            shapes=f['shapes']
        yy,xx=np.indices((137,193))
        test=np.column_stack([xx.ravel()/192,yy.ravel()/136])
        xt=src.bg.basis(test)[:,:3]
        for arm in ('explicit','fixed','learned'):
            if arm=='explicit':
                features=lambda x:src.prior.response(x,shapes)
            else:
                with np.load(path/f'{source}-{arm}.npz') as f:
                    weights=dict(f)
                features=lambda x:outputs(x,weights)
            ft=features(test)
            for task,shape in enumerate(families):
                episode=np.random.default_rng([412984,i,task])
                for cohort,truth_shape in [('recurring',shape),('novel',src.sample(episode)),('plain',None)]:
                    xy,y,truth=src.lesson(episode,truth_shape,24)
                    actual=np.rint(src.predict(test,truth)*192)
                    changed=actual!=np.rint(src.predict(test,truth,False)*192)
                    beta,idx,a=src.bg.fit(src.bg.basis(xy)[:,:3],features(xy),y,'joint-plane',None)
                    pred=xt@beta
                    if idx>=0:
                        pred+=a*ft[:,idx]
                    exact=np.rint(pred*192)==actual
                    rows.append(dict(archive=source,arm=arm,cohort=cohort,task=task,full=float(exact.mean()),
                                     changed=float(exact[changed].mean()) if changed.any() else None))
    (path/'results.json').write_text(json.dumps(rows))
    for arm in ('explicit','fixed','learned'):
        group=[r for r in rows if r['arm']==arm and r['cohort']=='recurring']
        print(arm,np.mean([r['full'] for r in group]),np.mean([r['changed'] for r in group]))


def run():
    path=Path(tempfile.mkdtemp(prefix='repair-distill-',dir=ROOT))
    plan=dict(archives=ARCHIVES,train_seeds=[61381,61382,61383],steps=1500,batch=256,features=96,
              supervision='only numerical function values on random coordinates, stable output channel per retained skill',
              controls='same shared sine/cosine network and Adam schedule with frequencies frozen or learned, exact archived functions',
              primary='24 sparse probes per anonymous recurring distortion, exact changed source columns vs explicit archive',
              tests='fresh planes, strengths and probes; include failed acquisitions; same explicit least-squares selector across arms')
    (path/'protocol.json').write_text(json.dumps(plan,indent=2))
    print(path,flush=True)
    for source,seed in zip(ARCHIVES,plan['train_seeds']):
        train(path,ROOT/source,seed)
    evaluate(path)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--evaluate',type=Path)
    args=parser.parse_args()
    if args.evaluate:
        evaluate(args.evaluate)
    else:
        run()
