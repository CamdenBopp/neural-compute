"""Learn first-pass shortlists with or without trajectory-count supervision."""
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile

import numpy as np

from . import learn_shortlist_verifier as prior


def load(directory):
    with ExitStack() as stack:
        data={k:stack.enter_context(np.load(directory/f'{k}.npz')) for k in ('first','second','features','hits')}
        for r in json.loads((directory/'results.json').read_text()):
            key=f"{r['scene']}-{r['layout']}"
            yield dict(scene=r['scene'],layout=r['layout'],source=r['source'],ref=r['outcomes']['error'],
                       x=np.column_stack((data['features'][key],data['first'][key])),
                       second=data['second'][key],hits=data['hits'][key])


def percentile(y):
    return ((y[:,None]>y).sum(1)+.5*(y[:,None]==y).sum(1))/len(y)


def run():
    root=prior.root
    out=Path(tempfile.mkdtemp(prefix='measurement-nominations-',dir=root))
    plan=dict(train='nominate-repairs-xy84cy61',test='nomination-holdout-eeq6qh14',
              primary='on off-center crossing compare four-slot ceiling and selected 10 Hz matches: predict withheld MSE vs direct first-pass error and true-count training',
              method='same 49 candidates per scene and 20 first-pass features; separate within-scene centered ridge models, shared penalty 0.1. Keep first-pass winner plus top three others, select by pooled first+second MSE.',
              controls='raw and within-scene percentile withheld rewards, true match-count labels, shuffled withheld rewards, nomination by first-pass magnitude error',
              limitations='archived synthetic mixtures on 18 sources disjoint from 30 training sources; same-recording bin splits can share raw waveform samples. Upstream fitter is frozen and pretrained.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    train=list(load(root/plan['train']))
    test=list(load(root/plan['test']))
    assert len(train)==180 and len(test)==108
    assert not ({r['source'] for r in train}&{r['source'] for r in test})
    rng=np.random.default_rng(24896)
    groups={k:[] for k in ('measurement','percentile','supervised','shuffled')}
    for r in train:
        m=-r['second']
        for k,y in [('measurement',m),('percentile',percentile(m)),('supervised',r['hits'][:,0]),('shuffled',rng.permutation(m))]:
            groups[k].append(dict(x=r['x'],h=y[:,None]))
    weights={k:prior.rank.fit(rows,slice(None)) for k,rows in groups.items()}
    np.savez(out/'weights.npz',**weights)
    rows=[]
    for r in test:
        first=r['x'][:,-1]
        base=int(np.argmin(first))
        scores={k:r['x']@w for k,w in weights.items()}
        scores['error']=-first
        outcomes={}
        for k,score in scores.items():
            ranked=np.argsort(-score,kind='stable')
            ids=np.r_[base,ranked[ranked!=base][:3]]
            chosen=ids[np.argmin((first+r['second'])[ids])]
            outcomes[k]=dict(ids=ids.tolist(),chosen=int(chosen),selected=r['hits'][chosen].tolist(),
                             ceiling=int(max(r['hits'][ids,0])),direct=int(r['hits'][ranked[0],0]))
        ctrl=outcomes['error']
        assert ctrl['selected']+[ctrl['ceiling']]==r['ref'][:3]
        # How often does a better withheld measurement pick the better track count?
        i,j=np.triu_indices(49,1)
        delta=r['hits'][i,0]-r['hits'][j,0]
        mask=delta!=0
        prod=delta[mask]*(r['second'][j]-r['second'][i])[mask]
        alignment=float(np.mean((prod>0)+.5*(prod==0))) if len(prod) else None
        rows.append(dict(scene=r['scene'],source=r['source'],layout=r['layout'],outcomes=outcomes,
                         measurement_agreement=alignment))
    (out/'results.json').write_text(json.dumps(rows))
    summary={}
    for layout in ('parallel','offcenter','near'):
        g=[r for r in rows if r['layout']==layout]
        totals={k:np.sum([[*r['outcomes'][k]['selected'],r['outcomes'][k]['ceiling'],r['outcomes'][k]['direct']] for r in g],axis=0).tolist() for k in g[0]['outcomes']}
        bysource=[]
        for source in sorted({r['source'] for r in g}):
            pair=[r['outcomes'] for r in g if r['source']==source]
            assert len(pair)==2
            bysource.append(np.sum([[a['measurement']['selected'][0]-a['error']['selected'][0],
                                     a['measurement']['ceiling']-a['error']['ceiling']] for a in pair],axis=0))
        d=np.array(bysource)
        samples=d[np.random.default_rng(8372).integers(18,size=(20000,18))].mean(1)
        valid=[r['measurement_agreement'] for r in g if r['measurement_agreement'] is not None]
        summary[layout]=dict(columns=['selected10','selected25','ceiling10','direct10'],totals=totals,
                             informative_scenes=len(valid),mean_pair_agreement=float(np.mean(valid)),
                             paired95_per_eight=np.quantile(samples,[.025,.975],axis=0).tolist())
        print(layout,summary[layout])
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out)


if __name__=='__main__':
    run()
