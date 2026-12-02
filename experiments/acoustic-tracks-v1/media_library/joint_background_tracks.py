"""Compare exclusive and coexisting background hypotheses with matched validation queries."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import field_noise_tracks as fields

count=fields.count


def profiles(x,residual,z):
    avg=residual.mean()
    t=fields.marginal(x[:,0],residual,z[:,0])
    f=fields.marginal(x[:,1],residual,z[:,1])
    return np.array([np.zeros(len(z)),np.full(len(z),avg),t,f,t*f/max(avg,1e-8)])


def choose(x,y,v,target,models,penalty):
    candidates={arm:[] for arm in ('exclusive','coexist','refit')}
    for k,p in enumerate(models):
        tr=count.fit.predict(x,p,'rss')
        pred=count.fit.predict(v,p,'rss')
        residual=np.sqrt(np.maximum(y*y-tr*tr,0))
        floors=profiles(x,residual,v)
        costs=((np.sqrt(pred**2+floors**2)-target)**2).mean(1)
        options=[(costs[i]+k*penalty,k,p,i) for i in range(5)]
        candidates['exclusive'].extend(options if k==0 else options[:1])
        candidates['coexist'].extend(options)
        candidates['refit'].extend(options)
        if k:
            # One alternating update. Choose a background by training error only.
            train_floors=profiles(x,residual,x)
            j=np.argmin(((np.sqrt(tr**2+train_floors**2)-y)**2).mean(1))
            if j:
                updated=count.fit.tune(x,np.sqrt(np.maximum(y*y-train_floors[j]**2,0)),p,'rss')
                prediction=np.sqrt(count.fit.predict(v,updated,'rss')**2+floors[j]**2)
                candidates['refit'].append((np.mean((target-prediction)**2)+k*penalty,k,updated,int(j)))
    return {arm:min(options,key=lambda option:option[0]) for arm,options in candidates.items()}


def run():
    out=Path(tempfile.mkdtemp(prefix='joint-field-',dir=fields.ROOT))
    plan=dict(fit=192,validate=32,penalty='locked targeted from variable-audio-58ngl8sf',
              cohorts=[['existing','manifest.json',157326,0],['fresh','manifest-followup.json',659328,0],['weak','manifest-followup.json',659328,-15]],
              primary='held-out 0 dB matched injected tracks, unmatched predictions and background-only false alarms for coexist vs exclusive',
              arms=['original flexible null competing with six track counts','add each null profile to every track candidate in power','also allow one background-subtracted track refit per count'],
              controls='identical original path, validation coordinates and count penalty; extra background options have no added complexity penalty',
              target='injected sweeps only; center second of each of 15 distinct recordings per source cohort')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    all_rows=[]
    nets=[]
    for i in range(3):
        with np.load(count.refine.div.SOURCE/f'{i}-image.npz') as f:
            nets.append(dict(f))
    penalty=json.loads((fields.ROOT/'variable-audio-58ngl8sf/locked.json').read_text())['targeted']
    for cohort,manifest,seed,snr in plan['cohorts']:
        rows=[]
        for i,r in enumerate(json.loads((fields.DATA/manifest).read_text())):
            signal=fields.recorded(fields.DATA/r['filename'])
            rms=np.mean(signal**2)**.5
            if rms<1e-8:
                raise ValueError(f"Silent source crop in {r['filename']}")
            for n in ([1,4] if snr else [0,1,4]):
                rng=np.random.default_rng([seed,i,n])
                start=fields.audio.LOW+fields.audio.BAND*rng.uniform(.4,.94,n)
                end=start-fields.audio.BAND*rng.uniform(.06,.38,n)
                tones,_,_=fields.audio.capture(start,end,rng.uniform(.45,1,n),rng.uniform(0,2*np.pi,n),False)
                sound=tones+signal/rms*(np.mean(tones**2)**.5*10**(-snr/20) if n else .5)
                _,coords,mag=fields.audio.spectrogram(sound,False)
                ids=rng.choice(len(coords),704,replace=False)
                x=coords[ids];y=np.rint(255*mag[ids]/mag.max())/255
                models=[np.empty((0,3))]
                for slot in range(6):
                    p,_=count.refine.advance(x[:192],y[:192],models[-1],np.random.default_rng([90312,i,slot]),nets[i%3],'three distinct')
                    models.append(p)
                pred=np.array([count.fit.predict(x[192:],p,'rss') for p in models])
                js=count.stage_queries(pred)
                for arm,(_,k,p,j) in choose(x[:192],y[:192],x[192:][js],y[192:][js],models,penalty).items():
                    rows.append(dict(cohort=cohort,clip=r['filename'],category=r['category'],count=n,arm=arm,choice=k,
                                     hit=count.matches(p,start,end),floor=j))
        all_rows.extend(rows)
        (out/'results.json').write_text(json.dumps(all_rows))
        for arm in ('exclusive','coexist','refit'):
            g=[s for s in rows if s['arm']==arm]
            print(out.name,cohort,arm,sum(s['hit'] for s in g),sum(s['choice']-s['hit'] for s in g),
                  sum(s['choice']>0 for s in g if s['count']==0),sum(s['choice']==0 for s in g if s['count']>0),flush=True)


if __name__=='__main__':
    run()
