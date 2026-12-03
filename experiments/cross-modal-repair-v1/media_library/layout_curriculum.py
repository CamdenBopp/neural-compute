"""Vary training layout and modality with paired procedural lessons."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import visual_repair_curriculum as visual

rank = visual.rank
root = rank.audio.m.ROOT


def lesson(seed,scene,layout,net,grid,noise,*,audit=False):
    if noise is None:
        _,x,y,start,end = visual.visual_scene(seed,scene,crossing=layout=='center')
    else:
        signed = {'parallel':(40,40),'center':(-80,80),'offcenter':(-32,96),'near':(8,72)}[layout]
        if scene%2:
            signed = signed[::-1]
        x,_,start,end,sound = rank.study.study.recording(seed,scene,40,include_waveform=True,pair_gaps=signed)
        mixture = sound+noise*np.sqrt((sound@sound)/(noise@noise))
        _,_,mag = rank.audio.spectrogram(mixture)
        y = np.rint(255*mag[[grid[tuple(c)] for c in x]])/255
    bank,idx = rank.study.estimate(x[:192],y[:192],x[192:288],y[192:288],net,seed,scene,True)
    features = rank.features(bank,x[192:288],y[192:288])
    hits = np.array([rank.study.floor.pipeline.experiment.prior.precision.counts(p,start,end) for p in bank])
    result = dict(x=features,h=hits,idx=idx)
    if audit:
        result.update(bank=bank,train=x[:192],train_y=y[:192],valid=x[192:288],target=y[192:288],start=start,end=end)
    return result


def run():
    out = Path(tempfile.mkdtemp(prefix='layout-lessons-',dir=root))
    plan = dict(train_seed=936189,test_seed=297418,lessons=60,primary='image balanced vs image parallel on offcenter 10 Hz audio matches. Secondary near misses, parallel retention, equivalent audio interventions.',
                layouts='center crossing at 1/2 during training. Test parallel, crossing at 1/4 or 3/4, converging/diverging near miss. Continuous mean absolute separation 40 Hz in all cases.',
                controls='crossing sign and near-miss direction time reversed on alternating audio scenes. Same scene draws per layout. One matched training seed, half crossing in balanced curricula, rotated within each background. No tuning.',
                test='30 field sources disjoint from audio training, previously used as project test backgrounds; fresh sweep seeds')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets = []
    for i in range(3):
        with np.load(rank.study.study.route.base.refine.div.SOURCE/f'{i}-image.npz') as f:
            nets.append(dict(f))
    _,coords,_ = rank.audio.spectrogram(np.ones(rank.audio.RATE))
    grid = {tuple(c):i for i,c in enumerate(coords)}
    train_files = []
    for name in ('manifest.json','manifest-followup.json'):
        train_files.extend(json.loads((rank.study.field.DATA/name).read_text()))
    test_files = json.loads((root/'floor-holdout-hghul_du/manifest.json').read_text())
    assert not ({f['src_file'] for f in train_files}&{f['src_file'] for f in test_files})
    weights = {}
    for modality in ('image','audio'):
        curricula = {name:[] for name in ('parallel','balanced','center')}
        for i,r in enumerate(train_files):
            noise = rank.study.field.recorded(rank.study.field.DATA/r['filename']) if modality=='audio' else None
            for k in range(2):
                scene=2*i+k
                pair = {name:lesson(plan['train_seed'],scene,name,nets[scene%3],grid,noise) for name in ('parallel','center')}
                for name in curricula:
                    key = ('center' if (k+i)%2 else 'parallel') if name=='balanced' else name
                    curricula[name].append(pair[key])
        for name,lessons in curricula.items():
            weights[modality+'_'+name] = rank.fit(lessons,slice(None))
        print(modality,'training complete',out,flush=True)
    np.savez(out/'weights.npz',**weights)
    rows = []
    for i,r in enumerate(test_files):
        noise = rank.study.field.recorded(rank.study.field.DATA/r['filename'])
        for k in range(2):
            scene=2*i+k
            for layout in ('parallel','offcenter','near'):
                data=lesson(plan['test_seed'],scene,layout,nets[scene%3],grid,noise)
                choices={name:int(np.argmax(data['x']@w)) for name,w in weights.items()}
                choices['magnitude']=data['idx']
                rows.append(dict(scene=scene,source=r['src_file'],layout=layout,choices=choices,hits=data['h'].tolist()))
        (out/'results.json').write_text(json.dumps(rows))
    for layout in ('parallel','offcenter','near'):
        g=[r for r in rows if r['layout']==layout]
        print(layout,{m:sum(r['hits'][r['choices'][m]][0] for r in g) for m in g[0]['choices']})
    print(out)


if __name__=='__main__':
    run()
