"""Evaluate background-only alternatives on annotated field recordings and synthetic controls."""
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from . import variable_acoustic_tracks as count

audio=count.audio
ROOT=audio.m.ROOT
DATA=ROOT.parent/'acoustic-backgrounds/esc10-test'


def recorded(file):
    raw=subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(file),'-ac','1','-ar','8000',
                                 '-f','f32le','-'])
    signal=np.frombuffer(raw,'<f4')
    center=len(signal)//2
    return signal[center-4000:center+4000].astype(float)


def noise(kind,rng):
    a=rng.normal(size=audio.RATE)
    if kind=='filtered':
        bins=np.fft.rfftfreq(len(a),1/audio.RATE)
        filt=np.exp(-.5*((bins-rng.uniform(650,1350))/80)**2)
        return np.fft.irfft(np.fft.rfft(a)*filt,n=len(a))
    t=np.arange(len(a))/audio.RATE
    return a*(.04+np.sin(np.pi*rng.uniform(2,5)*t)**8)


def marginal(x,y,z):
    centers=(np.arange(8)+.5)/8
    bins=np.minimum((x*8).astype(int),7)
    # Shrink each local mean with two observations at the global mean.
    level=(np.bincount(bins,weights=y,minlength=8)+2*y.mean())/(np.bincount(bins,minlength=8)+2)
    return np.interp(z,centers,level)


def run(snr_db=0):
    out=Path(tempfile.mkdtemp(prefix='field-noise-',dir=ROOT))
    manifest=json.loads((DATA/'manifest.json').read_text())
    plan=dict(seed=157326,sources=[r['filename'] for r in manifest],categories=['rain','sea_waves','crackling_fire'],
              synthetic=['filtered','pulsed'],counts=[0,1,4],snr_db=snr_db,fit=192,validate=32,
              source_selection='first metadata row for each category and fold, center second, resampled to 8 kHz; recorded categories are background labels, ground truth counts injected sweeps only',
              penalties='locked clean targeted penalty from variable-audio-58ngl8sf',
              primary='recorded background-only false positives flat vs flexible; false rejections and matched injected tracks',
              nulls='zero or flat; flexible adds 8-bin time, 8-bin frequency or separable product, all fit only on training, selected by validation loss')
    if snr_db!=0:
        plan.update(counts=[1,4],synthetic=[],primary='paired comparison at weaker signal level using identical recorded clips, injections and probes')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets=[]
    for i in range(3):
        with np.load(count.refine.div.SOURCE/f'{i}-image.npz') as f:
            nets.append(dict(f))
    examples=[(r['category'],r['filename'],recorded(DATA/r['filename'])) for r in manifest]
    for category in plan['synthetic']:
        for i in range(8):
            examples.append((category,str(i),noise(category,np.random.default_rng([plan['seed'],i,int(category=='pulsed')]))))
    penalty=json.loads((ROOT/'variable-audio-58ngl8sf/locked.json').read_text())['targeted']
    rows=[]
    for i,(category,clip,background) in enumerate(examples):
        rms=np.mean(background**2)**.5
        assert rms>1e-7
        for n in plan['counts']:
            rng=np.random.default_rng([plan['seed'],i,n])
            start=audio.LOW+audio.BAND*rng.uniform(.4,.94,n)
            end=start-audio.BAND*rng.uniform(.06,.38,n)
            tones,_,_=audio.capture(start,end,rng.uniform(.45,1,n),rng.uniform(0,2*np.pi,n),False)
            sound=tones+background/rms*(np.mean(tones**2)**.5*10**(-snr_db/20) if n else .5)
            _,coords,mag=audio.spectrogram(sound,False)
            ids=rng.choice(len(coords),704,replace=False)
            x=coords[ids];y=np.rint(255*mag[ids]/mag.max())/255
            models=[np.empty((0,3))]
            for slot in range(6):
                p,_=count.refine.advance(x[:192],y[:192],models[-1],np.random.default_rng([90312,i,slot]),
                                         nets[i%3],'three distinct')
                models.append(p)
            predictions=np.array([count.fit.predict(x[192:],p,'rss') for p in models])
            js=count.stage_queries(predictions)
            target=y[192:][js]
            losses=((predictions[:,js]-target)**2).mean(1)
            tr=y[:192];v=x[192:][js]
            t=marginal(x[:192,0],tr,v[:,0]);f=marginal(x[:192,1],tr,v[:,1])
            profiles=[np.zeros_like(t),np.full_like(t,tr.mean()),t,f,t*f/max(tr.mean(),1e-8)]
            err=np.array([np.mean((h-target)**2) for h in profiles])
            for arm,k in [('flat',2),('flexible',5)]:
                risk=losses+penalty*np.arange(7)
                risk[0]=min(err[:k])
                choice=int(np.argmin(risk))
                rows.append(dict(clip=clip,category=category,count=n,arm=arm,choice=choice,
                                 hit=count.matches(models[choice],start,end),null=int(np.argmin(err[:k]))))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for kind,cats in [('recorded',plan['categories']),('synthetic',plan['synthetic'])]:
        for arm in ['flat','flexible']:
            g=[r for r in rows if r['category'] in cats and r['arm']==arm]
            if not g:
                continue
            blank=[r for r in g if not r['count']]
            print(kind,arm,'false alarm',sum(r['choice']>0 for r in blank) if blank else 'untested',
                  'false blank',sum(r['choice']==0 for r in g if r['count']),
                  'hits',sum(r['hit'] for r in g),'extras',sum(r['choice']-r['hit'] for r in g))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--snr",type=float,default=0)
    run(parser.parse_args().snr)
