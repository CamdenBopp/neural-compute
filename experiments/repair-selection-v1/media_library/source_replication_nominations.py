"""Replicate the four-candidate nomination study on unused original recordings."""
import concurrent.futures
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from . import nominate_repairs as nominate

prior=nominate.audit.prior
rank=prior.rank
data=rank.study.field.DATA
seed=901452


def sources():
    used=set()
    for path in (data/'manifest.json',data/'manifest-followup.json',prior.root/'floor-holdout-hghul_du/manifest.json'):
        current=json.loads(path.read_text())
        used.update(r['src_file'] for r in current)
    prefix=current[0]['url'].rsplit('/',1)[0]
    with (data/'esc50.csv').open() as f:
        metadata=list(csv.DictReader(f))
    selected=[]
    for category in ('rain','sea_waves','crackling_fire'):
        count=0
        while count<6:
            before=count
            for fold in range(1,6):
                row=next((r for r in metadata if r['category']==category and r['fold']==str(fold)
                          and r['esc10']=='True' and r['src_file'] not in used),None)
                if row:
                    used.add(row['src_file'])
                    selected.append(dict(row,url=prefix+'/'+row['filename']))
                    count+=1
                if count==6:
                    break
            if count==before:
                raise ValueError('Insufficient distinct sources')
    return selected


def chunk(indexed):
    nets=prior.query.replicate.checkpoints()
    _,grid,_=rank.audio.spectrogram(np.ones(rank.audio.RATE))
    lookup={tuple(c):i for i,c in enumerate(grid)}
    rows=[]
    for i,r in indexed:
        noise=rank.study.field.recorded(data/r['filename'])
        if not np.any(noise):
            continue
        for scene in (2*i,2*i+1):
            for layout,gaps in prior.query.layouts.items():
                x,_,start,end,sound=rank.study.study.recording(seed,scene,40,include_waveform=True,pair_gaps=gaps[::-1] if scene%2 else gaps)
                mix=sound+noise*np.sqrt((sound@sound)/(noise@noise))
                _,_,mag=rank.audio.spectrogram(mix)
                y=np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
                bank,_=rank.study.estimate(x[:192],y[:192],x[192:288],y[192:288],nets[scene%3],seed,scene,True)
                power=np.maximum(y[:192]**2-prior.fit.predict(x[:192],bank[0],'rss')**2,0)
                fy=np.sqrt(np.maximum(y[:192]**2-rank.study.floor.floor_power(x[:192],power,x[:192]),0))
                pool=bank+list(prior.alternate(bank,x[:192],fy))[1:]
                bg=rank.study.floor.floor_power(x[:192],power,x[192:])
                pred=np.array([np.sqrt(prior.fit.predict(x[192:],p,'rss')**2+bg) for p in pool])
                error=(pred-y[192:])**2
                hits=np.array([rank.study.floor.pipeline.experiment.prior.precision.counts(p,start,end) for p in pool])
                rows.append(dict(scene=scene,source=r['src_file'],layout=layout,first=error[:,:96].mean(1),
                                 second=error[:,96:].mean(1),features=rank.features(pool,x[192:288],y[192:288]),hits=hits))
    return rows


def run():
    out=Path(tempfile.mkdtemp(prefix='nomination-holdout-',dir=prior.root))
    files=sources()
    plan=dict(seed=seed,files=files,primary='10 Hz offcenter selected and best available four-candidate recovery, balanced image vs magnitude-only nominations, same frozen comparison as nominate-repairs-xy84cy61',
              selection='six previously unused original source IDs per environmental category, round robin over folds, first eligible row. Two fresh mixtures per source per layout. Skip exact-silent middle crops without replacement.',
              secondary='near-miss ceiling and selected recovery; 25 Hz sensitivity, parallel retention; exact random fill',
              exclusions='all 60 original IDs in the two earlier manifests and floor-holdout-hghul_du')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    for r in files:
        path=data/r['filename']
        if not path.exists():
            tmp=path.with_suffix('.part')
            subprocess.run(['curl','-fsSL','--retry','3',r['url'],'-o',str(tmp)],check=True)
            tmp.replace(path)
        r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        r['silent']=not bool(np.any(rank.study.field.recorded(path)))
    (out/'manifest.json').write_text(json.dumps(files,indent=2))
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
        scenes=sum(ex.map(chunk,[list(enumerate(files))[i::4] for i in range(4)]),[])
    assert len(scenes)==len({(r['scene'],r['layout']) for r in scenes})==6*sum(not r['silent'] for r in files)
    nominate.evaluate(out,scenes)


if __name__=='__main__':
    run()
