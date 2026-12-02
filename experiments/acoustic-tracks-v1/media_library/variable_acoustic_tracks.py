"""Choose a track count on mixtures with zero to six descending sweeps."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import refine_track_candidates as refine

cur=refine.cur
audio=cur.audio
fit=refine.fit
PENALTIES=np.array([.00003,.0001,.0003,.001,.003])


def matches(p,start,end):
    t=np.linspace(0,1,101)
    truth=start[:,None]*(1-t)+end[:,None]*t
    pred=audio.LOW+audio.BAND*(p[:,:1]*(1-t)+p[:,1:2]*t)
    near=abs(pred[:,None]-truth[None,:]).mean(2)<=25
    ownership={}
    def assign(i,visited):
        for target in np.flatnonzero(near[i]):
            if target in visited:
                continue
            visited.add(target)
            if target not in ownership or assign(ownership[target],visited):
                ownership[target]=i
                return True
        return False
    return sum(assign(i,set()) for i in range(len(p)))


def stage_queries(preds):
    gap=abs(np.diff(preds,axis=0))
    order=np.argsort(-gap,axis=1,kind='stable')
    seen=set();result=[]
    for q in range(32):
        take=next(int(j) for j in order[q%len(order)] if j not in seen)
        seen.add(take);result.append(take)
    return result


def episode(seed,count,task,net,snr_db=None):
    rng=np.random.default_rng([seed,count,task])
    start=audio.LOW+audio.BAND*rng.uniform(.4,.94,count)
    end=start-audio.BAND*rng.uniform(.06,.38,count)
    sound,xy,y=audio.capture(start,end,rng.uniform(.45,1,count),rng.uniform(0,2*np.pi,count),normalize=False)
    if snr_db is not None:
        noise_rng=np.random.default_rng([9187,seed,count,task])
        signal_rms=np.mean(sound**2)**.5 if count else .5
        noisy=sound+noise_rng.normal(0,signal_rms*10**(-snr_db/20),len(sound))
        _,xy,y=audio.spectrogram(noisy,False)
    y=y/max(y.max(),1e-10)
    ids=rng.choice(len(xy),704,replace=False)
    coords=xy[ids];labels=np.rint(y[ids]*255)/255
    models=[np.empty((0,3))]
    for slot in range(6):
        new,_=refine.advance(coords[:192],labels[:192],models[-1],
                             np.random.default_rng([90312,task,slot]),net,'three distinct')
        models.append(new)
    forecasts=np.array([fit.predict(coords[192:],p,'rss') for p in models])
    hit=[matches(p,start,end) for p in models]
    losses={}
    floor_losses={}
    for name,js in [('random',np.arange(32)),('targeted',stage_queries(forecasts))]:
        losses[name]=((forecasts[:,js]-labels[192:][js])**2).mean(1).tolist()
        floor_losses[name]=float(np.mean((labels[:192].mean()-labels[192:][js])**2))
    return dict(count=count,task=task,hit=hit,loss=losses,null_floor=floor_losses)


def scores(rows,policy,penalty):
    ret=[]
    for r in rows:
        n=r['count']
        if policy=='fixed':
            choice=4
        elif policy=='supplied':
            choice=n
        else:
            choice=int(np.argmin(np.array(r['loss'][policy])+penalty*np.arange(7)))
        hit=r['hit'][choice]
        ret.append(dict(task=r['task'],count=n,choice=choice,hit=hit,
                        f1=2*hit/(n+choice) if n+choice else 1.))
    return ret


def run():
    out=Path(tempfile.mkdtemp(prefix='variable-audio-',dir=audio.m.ROOT))
    plan=dict(development_seed=324938,test_seed=861952,counts=list(range(7)),development_per_count=8,test_per_count=16,
              fit=192,validation=32,pool=512,proposals=32,refinements=3,
              primary='test macro episode track F1 and exact count for random and disagreement validation, penalties tuned separately on development F1',
              penalties=PENALTIES.tolist(),metric='maximum-cardinality one-to-one track matching within 25 Hz mean error; empty/empty F1=1; fixed-four and supplied-count controls',
              limitations='known measurement window and descending linear track model; noiseless silence; all seven candidate sizes evaluated')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets=[]
    for rep in range(3):
        with np.load(refine.div.SOURCE/f'{rep}-image.npz') as f:
            nets.append(dict(f))
    def collect(seed,k):
        return [episode(seed,count,i,nets[i%3]) for count in range(7) for i in range(k)]
    dev=collect(plan['development_seed'],8)
    penalties={}
    for policy in ('random','targeted'):
        penalties[policy]=float(max(PENALTIES,key=lambda pen:np.mean([s['f1'] for s in scores(dev,policy,pen)])))
    (out/'development.json').write_text(json.dumps(dev))
    (out/'locked.json').write_text(json.dumps(penalties))
    print(out,penalties,flush=True)
    test=collect(plan['test_seed'],16)
    (out/'test-fits.json').write_text(json.dumps(test))
    results={p:scores(test,p,penalties.get(p,0)) for p in ('random','targeted','fixed','supplied')}
    (out/'results.json').write_text(json.dumps(results))
    for policy,g in results.items():
        print(policy,sum(r['count']==r['choice'] for r in g),sum(r['hit'] for r in g),
              sum(r['choice']-r['hit'] for r in g),round(np.mean([r['f1'] for r in g]),4),
              [sum(r['choice']==n for r in g if r['count']==n) for n in range(7)])


if __name__=='__main__':
    run()
