"""Nominate from a frozen repair pool using visual lessons and verify using audio."""
import concurrent.futures
import itertools
import json
from pathlib import Path
import tempfile

import numpy as np

from . import shortlist_sweep_repairs as audit

root=audit.prior.root


def run():
    out=Path(tempfile.mkdtemp(prefix='nominate-repairs-',dir=root))
    seeds=audit.prior.query.replicate.seeds
    plan=dict(pool='slope-split-5nxscdpd',primary='offcenter selected10 and ceiling10 for balanced image nominations averaged over five frozen training seeds vs top four by first-pass MSE',
              controls='include first-pass winner in every shortlist, then three distinct indices by image score or MSE; exact uniform random-fill expectation. Same first+second pass magnitude MSE for final choice. Compare parallel-only image curricula.',
              secondary='25 Hz recovery; nomination beyond original top four; number of sources helped and harmed; headroom in each shortlist',
              archival='same 180 scenes and original validation/audit points as preceding study')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(audit.chunk,list(range(i,30,4)),True) for i in range(4)]
        scenes=sum([f.result() for f in futures],[])
    assert len(scenes)==len({(r['layout'],r['scene']) for r in scenes})==180
    reference=json.loads((root/'shortlist-6qyq0ivk/results.json').read_text())
    old={(r['scene'],r['layout']):r for r in reference}
    evaluate(out,scenes,old)


def evaluate(out,scenes,old=None):
    seeds=audit.prior.query.replicate.seeds
    weights={}
    for seed in seeds:
        with np.load(root/'layout-replication-droy399x'/f'{seed}.npz') as f:
            weights.update({f'{name}-{seed}':f[name] for name in f})
    triples=np.array(list(itertools.combinations(range(48),3)))
    rows=[]
    for r in scenes:
        order=np.argsort(r['first'],kind='stable')
        base=order[0]
        total=r['first']+r['second']
        hits=r['hits']
        nominations={'error':order[:4]}
        for arm,w in weights.items():
            ranked=np.argsort(-(r['features']@w),kind='stable')
            nominations[arm]=np.r_[base,ranked[ranked!=base][:3]]
        outcomes={}
        for arm,ids in nominations.items():
            chosen=ids[np.argmin(total[ids])]
            outcomes[arm]=[*hits[chosen].tolist(),int(max(hits[ids,0])),int(chosen not in order[:4])]
        rand=np.column_stack((np.full(len(triples),base),order[1:][triples]))
        chosen=rand[np.arange(len(rand)),np.argmin(total[rand],axis=1)]
        outcomes['random']=[*hits[chosen].mean(0).tolist(),float(hits[rand,0].max(1).mean()),float(np.mean(~np.isin(chosen,order[:4])))]
        if old is not None:
            ref=old[r['scene'],r['layout']]
            assert outcomes['error'][::2]==ref['scores']['error'][2]
            assert np.isclose(outcomes['random'][2],ref['random_oracle'][2])
        rows.append(dict(scene=r['scene'],source=r['source'],layout=r['layout'],outcomes=outcomes))
    for key in ('first','second','hits','features'):
        np.savez_compressed(out/f'{key}.npz',**{f"{r['scene']}-{r['layout']}":r[key] for r in scenes})
    (out/'results.json').write_text(json.dumps(rows))
    summary={}
    for layout in audit.prior.query.layouts:
        group=[r for r in rows if r['layout']==layout]
        totals={arm:np.sum([r['outcomes'][arm] for r in group],axis=0) for arm in group[0]['outcomes']}
        d=np.array([[[sum(r['outcomes'][f'balanced-{s}'][j]-r['outcomes']['error'][j] for r in group if r['source']==src) for j in (0,2)] for src in sorted({r['source'] for r in group})] for s in seeds])
        rng=np.random.default_rng(436)
        draws=d[rng.integers(len(seeds),size=(20000,len(seeds),1)),rng.integers(d.shape[1],size=(20000,1,d.shape[1]))].mean((1,2))
        summary[layout]=dict(columns=['selected10','selected25','ceiling10','final choices outside MSE top four'],
                means={**{k:totals[k].tolist() for k in ('error','random')},**{k:np.mean([totals[f'{k}-{s}'] for s in seeds],axis=0).tolist() for k in ('balanced','parallel')}},
                diff_per_seed=d.sum(1).tolist(),paired_interval_per_eight=np.quantile(draws,[.025,.975],axis=0).tolist())
        print(layout,summary[layout]['means'],flush=True)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out)


if __name__=='__main__':
    run()
