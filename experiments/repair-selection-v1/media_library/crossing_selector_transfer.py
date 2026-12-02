"""Test frozen image- and audio-trained repair selectors on paired track layouts."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import learn_repair_selector as rank


def run():
    root = rank.audio.m.ROOT
    out = Path(tempfile.mkdtemp(prefix='crossing-transfer-',dir=root))
    plan = dict(seed=491376,weights='visual-selector-384i52b9',backgrounds='floor-holdout-hghul_du',
                scenes=60,primary='10 Hz matches image60 vs magnitude on crossing scenes',
                control='corresponding parallel scenes. Mean separation over continuous normalized time is 40 Hz for both. Identical random draws for two outer sweeps, pair center path, amplitudes, phases, probe indices and field crop.',
                budgets='same frozen adaptive fitter, 192 fitting and 96 validation values, 25 repairs per scene and 0 dB RMS SNR',
                scope='two fresh synthetic scenes per previously used evaluation background; four known linear tracks; pair crosses halfway through recording')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with np.load(root/plan['weights']/'weights.npz') as w:
        weights = dict(w)
    files = json.loads((root/plan['backgrounds']/'manifest.json').read_text())
    nets = []
    for i in range(3):
        with np.load(rank.study.study.route.base.refine.div.SOURCE/f'{i}-image.npz') as f:
            nets.append(dict(f))
    _,coords,_ = rank.audio.spectrogram(np.ones(rank.audio.RATE))
    lookup = {tuple(c):i for i,c in enumerate(coords)}
    rows = []
    for i,r in enumerate(files):
        noise = rank.study.field.recorded(rank.study.field.DATA/r['filename'])
        for k in range(2):
            scene = 2*i+k
            for layout in ('parallel','crossing'):
                x,_,start,end,sound = rank.study.study.recording(plan['seed'],scene,40,
                                                                 include_waveform=True,crossing=layout=='crossing')
                mixture = sound + noise*np.sqrt((sound@sound)/(noise@noise))
                _,_,mag = rank.audio.spectrogram(mixture)
                y = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
                bank,idx = rank.study.estimate(x[:192],y[:192],x[192:288],y[192:288],nets[scene%3],plan['seed'],scene,True)
                xx = rank.features(bank,x[192:288],y[192:288])
                choices = {key:int(np.argmax(xx@w)) for key,w in weights.items()}
                choices['magnitude'] = idx
                hits = [rank.study.floor.pipeline.experiment.prior.precision.counts(p,start,end) for p in bank]
                rows.append(dict(scene=scene,source=r['src_file'],layout=layout,choices=choices,hits=hits))
        (out/'results.json').write_text(json.dumps(rows))
    summary = {}
    differences = {}
    for layout in ('parallel','crossing'):
        group = [r for r in rows if r['layout']==layout]
        totals = {k:np.sum([r['hits'][r['choices'][k]] for r in group],axis=0).tolist() for k in group[0]['choices']}
        by_source = {}
        for r in group:
            delta = r['hits'][r['choices']['image60']][0]-r['hits'][r['choices']['magnitude']][0]
            by_source[r['source']] = by_source.get(r['source'],0)+delta
        differences[layout] = np.array([by_source[r['src_file']] for r in files])
        d = differences[layout]
        ci = np.quantile(np.random.default_rng(873).choice(d,(20000,len(d))).mean(1),[.025,.975])
        summary[layout] = dict(totals=totals,oracle10=sum(max(h[0] for h in r['hits']) for r in group),
                               wins=int(sum(d>0)),ties=int(sum(d==0)),losses=int(sum(d<0)),
                               mean_per_eight=float(d.mean()),interval=ci.tolist())
    d = differences['crossing']-differences['parallel']
    summary['interaction'] = dict(mean=float(d.mean()),interval=np.quantile(np.random.default_rng(873).choice(d,(20000,len(d))).mean(1),[.025,.975]).tolist())
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out,summary)


if __name__=='__main__':
    run()
