"""Can supervised selection of repairs on grayscale line images transfer to audio?"""
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image

from . import learn_repair_selector as rank


def visual_scene(seed,scene, *, crossing=False):
    rng = np.random.default_rng([seed,scene])
    center = rng.uniform(.45,.55)
    drift = rng.uniform(.055,.13)*(-1 if scene%2 else 1)
    mid = np.array([center-.02,center+.02,rng.uniform(.16,.24),rng.uniform(.76,.84)])
    slope = np.array([drift,drift,rng.uniform(-.15,.15),rng.uniform(-.15,.15)])
    if crossing:
        mid[:2] = center
        slope[:2] += np.array([-.08,.08])
    start,end = mid-slope/2,mid+slope/2
    yy,xx = np.mgrid[0:128,0:192]
    x,y = xx/191,yy/127
    delta = y[:,:,None]-(start+x[:,:,None]*slope)
    lines = rng.uniform(.5,1,4)*np.exp(-.5*(delta/rng.uniform(.018,.035,4))**2)
    coarse = rng.uniform(0,1,(8,12)).astype('float32')
    texture = np.asarray(Image.fromarray(coarse).resize((192,128),Image.Resampling.BILINEAR))
    image = lines.max(2)+texture*rng.uniform(.2,.6)+rng.normal(0,.05,x.shape)
    image = np.rint(255*np.clip(image/image.max(),0,1)).astype('uint8')
    ids = rng.choice(image.size,288,replace=False)
    points = np.column_stack([x.ravel()[ids],y.ravel()[ids]])
    return image,points,image.ravel()[ids]/255,500+1000*start,500+1000*end


def run():
    root = rank.audio.m.ROOT
    old = root/'learn-select-n2wnlvp3'
    out = Path(tempfile.mkdtemp(prefix='visual-selector-',dir=root))
    plan = dict(seed=827364,visual_scenes=60,primary='10 Hz matches image-trained selector vs magnitude selector at 40 Hz on frozen audio test; compare 60 audio lessons',
                secondary='30 audio + 30 image vs 30 and 60 audio; test 80 Hz transfer; within-scene shuffled image targets',
                constraints='same feature extraction, ridge penalty, frozen proposal checkpoints and bank size. Four line slopes and layouts share the synthetic audio task prior. Generated 192x128 grayscale Gaussian lines with smooth random background and pixel noise.',
                test_source=old.name)
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets = []
    for i in range(3):
        with np.load(rank.study.study.route.base.refine.div.SOURCE/f'{i}-image.npz') as f:
            nets.append(dict(f))
    visual = []
    for scene in range(plan['visual_scenes']):
        image,x,y,start,end = visual_scene(plan['seed'],scene)
        if scene==0:
            Image.fromarray(image).save(out/'training-example.png')
        bank,_ = rank.study.estimate(x[:192],y[:192],x[192:],y[192:],nets[scene%3],plan['seed'],scene,True)
        hits = np.array([rank.study.floor.pipeline.experiment.prior.precision.counts(p,start,end) for p in bank])
        visual.append(dict(x=rank.features(bank,x[192:],y[192:]),h=hits))
    train = [dict(x=np.array(r['x']),h=np.array(r['h'])) for r in json.loads((old/'train.json').read_text())]
    rng = np.random.default_rng(837)
    shuffled = [dict(x=r['x'],h=r['h'][rng.permutation(len(r['h']))]) for r in visual]
    groups = {'image60':visual,'audio60':train,'audio30':train[::2],
              'mixed60':train[::2]+visual[1::2],'shuffled60':shuffled}
    weights = {k:rank.fit(rows,slice(None)) for k,rows in groups.items()}
    np.savez(out/'weights.npz',**weights)
    np.savez_compressed(out/'visual-training.npz',x=np.stack([r['x'] for r in visual]),h=np.stack([r['h'] for r in visual]))
    with np.load(old/'weights.npz') as f:
        np.testing.assert_allclose(weights['audio60'],f['full'])
    rows = []
    for r in json.loads((old/'test.json').read_text()):
        x = np.array(r['x'])
        choices = {k:int(np.argmax(x@w)) for k,w in weights.items()}
        assert choices['audio60']==r['choices']['full']
        choices['magnitude']=r['choices']['magnitude']
        rows.append(dict(scene=r['scene'],source=r['source'],gap=r['gap'],choices=choices,
                         matches={k:r['h'][i] for k,i in choices.items()}))
    (out/'results.json').write_text(json.dumps(rows))
    for gap in (40,80):
        g = [r for r in rows if r['gap']==gap]
        print(gap,{k:sum(r['matches'][k][0] for r in g) for k in g[0]['matches']})
    print(out)


if __name__=='__main__':
    run()
