"""Learn shortlist verification on source-disjoint cached repair outcomes."""
import json
import tempfile
from contextlib import ExitStack
from pathlib import Path

import numpy as np

from . import nominate_repairs as nomination

root=nomination.root
seeds=nomination.audit.prior.query.replicate.seeds
rank=nomination.audit.prior.rank


def examples(directory,weights):
    rows=[]
    with ExitStack() as stack:
        arrays={k:stack.enter_context(np.load(directory/f'{k}.npz')) for k in ('hits','first','second','features')}
        for r in json.loads((directory/'results.json').read_text()):
            key=f"{r['scene']}-{r['layout']}"
            h,first,second,x=[arrays[k][key] for k in ('hits','first','second','features')]
            order=np.argsort(first,kind='stable')
            features=np.column_stack((x,first,second))
            for seed in seeds:
                image=np.argsort(-(x@weights[seed]),kind='stable')
                short=np.r_[order[0],image[image!=order[0]][:3]]
                for family,ids in [('image',short),('error',order[:4])]:
                    a=features[ids]
                    baseline=int(np.argmin(a[:,-2:].sum(1)))
                    label='error' if family=='error' else f'balanced-{seed}'
                    assert h[ids[baseline]].tolist()==r['outcomes'][label][:2]
                    rows.append(dict(scene=r['scene'],layout=r['layout'],source=r['source'],seed=seed,family=family,
                                     x=a,h=h[ids],ids=ids.tolist(),baseline=baseline))
    return rows


def run():
    out=Path(tempfile.mkdtemp(prefix='learn-shortlist-',dir=root))
    plan=dict(train='nominate-repairs-xy84cy61',test='nomination-holdout-eeq6qh14',
              primary='learned final choice vs pooled magnitude MSE on identical balanced-image shortlists, off-center crossing, 10 Hz matches',
              training='separate centered ridge for each fixed seed and nomination family using 180 training scenes each; supplied matched counts, ridge coefficient 0.1, no tuning',
              comparisons='full: archived 19 features plus first and second magnitude MSE; first pass only: first 20 features; error pair only: two MSEs; proxy: first 20 features predict negative withheld MSE on training; pure image rank; identical design on error-only shortlists',
              scope='archival source-disjoint evaluation; test cohort previously studied; no new acquisition')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    weights={}
    for seed in seeds:
        with np.load(root/'layout-replication-droy399x'/f'{seed}.npz') as f:
            weights[seed]=f['balanced']
    train=examples(root/plan['train'],weights)
    arms={'full':slice(None),'first':slice(None,-1),'two_errors':slice(-2,None),'proxy':slice(None,-1)}
    models={}
    for seed in seeds:
        for family in ('image','error'):
            g=[r for r in train if (r['seed'],r['family'])==(seed,family)]
            assert len(g)==180
            for arm,col in arms.items():
                lessons=g if arm!='proxy' else [dict(x=r['x'],h=-r['x'][:,-1:]) for r in g]
                models[f'{seed}_{family}_{arm}']=rank.fit(lessons,col)
    np.savez(out/'weights.npz',**models)
    test=examples(root/plan['test'],weights)
    assert len(test)==108*2*5
    assert not ({r['source'] for r in train}&{r['source'] for r in test})
    results=[]
    for r in test:
        scores={arm:int(np.argmax(r['x'][:,col]@models[f"{r['seed']}_{r['family']}_{arm}"])) for arm,col in arms.items()}
        scores.update(magnitude=r['baseline'],visual=int(np.argmax(r['x'][:,:19]@weights[r['seed']])))
        results.append(dict(source=r['source'],scene=r['scene'],layout=r['layout'],seed=r['seed'],family=r['family'],ids=r['ids'],
                            choices=scores,hits=r['h'].tolist()))
    (out/'results.json').write_text(json.dumps(results))
    summary={}
    for family in ('image','error'):
        summary[family]={}
        for layout in nomination.audit.prior.query.layouts:
            g=[r for r in results if (r['layout'],r['family'])==(layout,family)]
            totals={k:(np.sum([r['hits'][r['choices'][k]] for r in g],axis=0)/5).tolist() for k in g[0]['choices']}
            src=sorted({r['source'] for r in g})
            d=np.zeros((5,len(src)))
            wins=losses=0
            for r in g:
                delta=r['hits'][r['choices']['full']][0]-r['hits'][r['choices']['magnitude']][0]
                wins+=delta>0
                losses+=delta<0
                d[seeds.index(r['seed']),src.index(r['source'])]+=delta
            rng=np.random.default_rng(61021)
            draws=d[rng.integers(5,size=(20000,5,1)),rng.integers(len(src),size=(20000,1,len(src)))].mean((1,2))
            summary[family][layout]=dict(totals=totals,ceiling=sum(max(h[0] for h in r['hits']) for r in g)/5,
                differences=d.sum(1).tolist(),mean_scenes_improved=wins/5,mean_scenes_harmed=losses/5,
                interval_per_eight=np.quantile(draws,[.025,.975]).tolist())
            print(family,layout,totals)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out)


if __name__=='__main__':
    run()
