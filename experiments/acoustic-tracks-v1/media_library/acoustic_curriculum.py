"""Controlled image-to-audio pretraining under matched proposal-learning budgets."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import window_track_search as search

audio=search.audio
learner=audio.exp.learner


def measurements(seed,task):
    rng=np.random.default_rng([seed,task])
    starts=audio.LOW+audio.BAND*rng.uniform(.4,.94,4)
    ends=starts-audio.BAND*rng.uniform(.06,.38,4)
    amps=rng.uniform(.45,1,4)
    _,coords,mag=audio.capture(starts,ends,amps,rng.uniform(0,2*np.pi,4))
    ids=rng.choice(len(coords),384,replace=False)
    x=coords[ids]
    d=1/(1+(starts-ends)/audio.BAND)
    shapes=np.column_stack([d*(starts-audio.LOW)/audio.BAND,.065*d,d,amps/amps.max(),np.ones((4,2))])
    return x,np.rint(mag[ids]*255)/255,np.rint(audio.m.pred(x,shapes)*255)/255,starts,ends


def examples(seed,count,domain,grouped=False):
    features=[];labels=[]
    for task in range(count):
        x,sound,image,_,_=measurements(seed,task)
        y=image if domain=='image' else sound
        params=np.empty((0,3))
        for slot in range(task%4):
            params=search.grow(x[:192],y[:192],params,np.random.default_rng([seed,task,slot]),'uniform slopes',None)
        base=search.fit.predict(x,params,'rss') if len(params) else np.zeros(len(x))
        pack=learner.pool(x[:192],y[:192],base[:192],np.random.default_rng([seed,task,11]))
        if pack is None:
            continue
        c,d,f,_=pack
        d=np.maximum(d,1e-6)
        options=np.column_stack([c/d,(c-1+d)/d,np.ones(len(c))])
        options=np.clip(options,[-.2,-.2,.001],[1.2,1.2,1.5])
        atoms=search.fit.fields(x[192:],options)
        error=np.sqrt(np.maximum(0,y[192:]**2-base[192:]**2))
        amp=np.clip((error@atoms)/np.maximum((atoms**2).sum(0),1e-12),.001,1.5)
        loss=((np.sqrt(base[192:,None]**2+(amp*atoms)**2)-y[192:,None])**2).mean(0)
        features.append(f[:,:9]);labels.append(loss<=np.quantile(loss,.1))
    if grouped:
        return list(zip(features,labels))
    return np.vstack(features),np.concatenate(labels)


def run():
    out=Path(tempfile.mkdtemp(prefix='acoustic-curriculum-',dir=audio.m.ROOT))
    plan=dict(repeats=3,pretrain_tasks=96,target_tasks=24,test_tasks_per_repeat=40,
              arms=['small audio repeated','image','shuffled image','extra audio','heuristic'],
              curriculum='600 pretraining and 200 fine-tuning Adam updates; common normalization from 24 target lessons; pretrain shapes and audio share underlying training geometries, separate from target and test',
              labels='top decile independent numerical RSS window fit; common proposal features excluding explicit heuristic score',
              primary='one-to-one tracks with mean error <=25 Hz, image then audio vs repeated small audio and shuffled image then audio; 32 proposals per slot with frozen exponent four')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows=[]
    for rep in range(3):
        x,y=examples(728320+rep,24,'audio')
        normalization=(x.mean(0),x.std(0)+1e-6)
        vis,vlabels=examples(523897+rep,96,'image')
        aud,alabels=examples(523897+rep,96,'audio')
        choices={'small audio repeated':(x,y),'image':(vis,vlabels),
                 'shuffled image':(vis,np.random.default_rng(758+rep).permutation(vlabels)),
                 'extra audio':(aud,alabels)}
        nets={}
        for name,(data,labels) in choices.items():
            first=learner.train(data,labels,5187+rep,steps=600,normalization=normalization)
            final=learner.train(x,y,6231+rep,steps=200,initial=first,normalization=normalization)
            np.savez(out/f'{rep}-{name.replace(" ","-")}.npz',**final)
            nets[name]=final
        for task in range(40):
            pts,obs,_,start,end=measurements(478201+rep,task)
            for name in plan['arms']:
                params=np.empty((0,3))
                for slot in range(4):
                    policy='visual ranking' if name in nets else 'heuristic ranking'
                    params=search.grow(pts[:192],obs[:192],params,np.random.default_rng([91852,task,slot]),policy,nets.get(name))
                params=search.fit.tune(pts[:192],obs[:192],params,'rss')
                pitch=search.fit.errors(params,start,end)
                rows.append(dict(repeat=rep,task=task,arm=name,recovered=int(sum(pitch<=25)),mae=float(pitch.mean())))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for name in plan['arms']:
        g=[r for r in rows if r['arm']==name]
        print(name,[sum(r['recovered'] for r in g if r['repeat']==i) for i in range(3)],
              sum(r['recovered']==4 for r in g),round(np.median([r['mae'] for r in g]),2))


if __name__=='__main__':
    run()
