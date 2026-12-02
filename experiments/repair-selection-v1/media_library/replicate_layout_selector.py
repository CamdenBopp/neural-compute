"""Replicate a curriculum effect while holding the test candidates fixed."""
import concurrent.futures
import json
from pathlib import Path
import tempfile

import numpy as np

from . import layout_curriculum as layout

rank = layout.rank
root = layout.root
prior = root/'layout-lessons-g5i6p1xk'
seeds = (372951,815072,406219,954183,618437)


def checkpoints():
    out=[]
    for i in range(3):
        with np.load(rank.study.study.route.base.refine.div.SOURCE/f'{i}-image.npz') as f:
            out.append(dict(f))
    return out


def train(seed):
    nets=checkpoints()
    groups={'parallel':[],'balanced':[]}
    for scene in range(60):
        net=nets[scene%3]
        straight=layout.lesson(seed,scene,'parallel',net,None,None)
        groups['parallel'].append(straight)
        cross=(scene%2+scene//2)%2
        mixed=layout.lesson(seed,scene,'center',net,None,None) if cross else straight
        groups['balanced'].append(mixed)
    return {name:rank.fit(rows,slice(None)) for name,rows in groups.items()}


def fixed_rule(data):
    # Weight each measurement once, using the original (pre-repair) track set.
    fit=rank.study.study.route.fit
    p=data['bank'][0]
    valid=data['valid']
    strengths=np.sort(fit.fields(valid,p)**2,axis=1)
    floor_train=np.maximum(data['train_y']**2-fit.predict(data['train'],p,'rss')**2,0)
    bg=rank.study.floor.floor_power(data['train'],floor_train,valid)
    reliability=1-strengths[:,-2]/np.maximum(strengths[:,-1]+bg,1e-12)
    pred=np.array([np.sqrt(fit.predict(valid,c,'rss')**2+bg) for c in data['bank']])
    errors=(pred-data['target'])**2
    assert int(np.argmin(errors.mean(1)))==data['idx']
    return int(np.argmin(errors@reliability))


def test_cache():
    files=json.loads((root/'floor-holdout-hghul_du/manifest.json').read_text())
    old={(r['scene'],r['layout']):r for r in json.loads((prior/'results.json').read_text())}
    nets=checkpoints()
    _,coords,_=rank.audio.spectrogram(np.ones(rank.audio.RATE))
    grid={tuple(c):i for i,c in enumerate(coords)}
    rows=[]
    for i,r in enumerate(files):
        noise=rank.study.field.recorded(rank.study.field.DATA/r['filename'])
        for scene in (2*i,2*i+1):
            for name in ('parallel','offcenter','near'):
                d=layout.lesson(297418,scene,name,nets[scene%3],grid,noise,audit=True)
                ref=old[scene,name]
                assert d['h'].tolist()==ref['hits'] and d['idx']==ref['choices']['magnitude']
                rows.append(dict(scene=scene,source=r['src_file'],layout=name,x=d['x'],h=d['h'],
                                 magnitude=d['idx'],fixed=fixed_rule(d)))
    return rows


def run():
    out=Path(tempfile.mkdtemp(prefix='layout-replication-',dir=root))
    plan=dict(seeds=seeds,primary='balanced minus all-parallel image lessons, all-track 10 Hz matches on off-center crossing; five independent 60-image curricula on a common archived audio cohort',
              secondary='parallel and near-miss retention, 25 Hz counts, central pair counts, fixed-rule baseline',
              fixed='Downweight interference using one minus second-strongest predicted track power divided by strongest plus estimated background power; apply same weights to all 25 candidates. Lock to original track geometry.',
              test=prior.name)
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    print(out,flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        test=pool.submit(test_cache)
        futures={pool.submit(train,seed):seed for seed in seeds}
        trained={}
        for fut in concurrent.futures.as_completed(futures):
            seed=futures[fut]
            trained[seed]=fut.result()
            np.savez(out/f'{seed}.npz',**trained[seed])
            print('finished training',seed,flush=True)
        rows=test.result()
    central={(r['scene'],r['layout']):r for r in json.loads((prior/'central-results.json').read_text())}
    decisions=[]
    for r in rows:
        choices={f'{seed}-{arm}':int(np.argmax(r['x']@w)) for seed in seeds for arm,w in trained[seed].items()}
        choices.update(fixed=r['fixed'],magnitude=r['magnitude'])
        c=central[r['scene'],r['layout']]['central']
        decisions.append(dict(scene=r['scene'],source=r['source'],layout=r['layout'],choices=choices,
                              outcomes={k:[*r['h'][v].tolist(),c[v]] for k,v in choices.items()}))
    (out/'results.json').write_text(json.dumps(decisions))
    for name in ('parallel','offcenter','near'):
        g=[r for r in decisions if r['layout']==name]
        print(name,{k:sum(r['outcomes'][k][0] for r in g) for k in g[0]['outcomes']},flush=True)


if __name__=='__main__':
    run()
