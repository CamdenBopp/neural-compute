"""Measure shortlist headroom and use 96 new spectrogram bins to rerank it."""
import concurrent.futures
import json
from math import comb
from pathlib import Path
import tempfile

import numpy as np

from . import slope_split_control as prior

budgets=(1,2,4,8,16,49)


def ordered_lists(loss):
    order=np.argsort(loss,kind='stable').tolist()
    # Start with the overall winner, then take the best from the less represented family.
    balanced=[order[0]]
    groups=[[i for i in order if lo<=i<=hi and i!=order[0]] for lo,hi in ((1,24),(25,48))]
    counts=[int(1<=order[0]<=24),int(order[0]>=25)]
    while any(groups):
        k=min((k for k in range(2) if groups[k]),key=lambda k:(counts[k],loss[groups[k][0]]))
        balanced.append(groups[k].pop(0))
        counts[k]+=1
    if 0 not in balanced:
        balanced.append(0)
    return dict(error=order,balanced=balanced)


def random_ceiling(hits,first,k):
    # Include the original winner; sample the other k-1 slots uniformly without replacement.
    rest=np.delete(hits,first)
    result=int(hits[first])
    for level in range(result+1,int(max(hits))+1):
        result+=1-comb(int(np.sum(rest<level)),k-1)/comb(len(rest),k-1)
    return result


def chunk(indices, export_candidates=False):
    rank=prior.rank
    reference=json.loads((prior.root/'slope-split-5nxscdpd/results.json').read_text())
    ref={(r['scene'],r['layout']):r for r in reference}
    files=json.loads((prior.root/'floor-holdout-hghul_du/manifest.json').read_text())
    nets=prior.query.replicate.checkpoints()
    _,coords,_=rank.audio.spectrogram(np.ones(rank.audio.RATE))
    grid={tuple(c):i for i,c in enumerate(coords)}
    result=[]
    for i in indices:
        noise=rank.study.field.recorded(rank.study.field.DATA/files[i]['filename'])
        for scene in (2*i,2*i+1):
            for layout,gaps in prior.query.layouts.items():
                x,_,_,_,sound=rank.study.study.recording(prior.SEED,scene,40,include_waveform=True,pair_gaps=gaps[::-1] if scene%2 else gaps)
                assert len(np.unique(x,axis=0))==384
                mix=sound+noise*np.sqrt((sound@sound)/(noise@noise))
                _,_,mag=rank.audio.spectrogram(mix)
                y=np.rint(255*mag[[grid[tuple(c)] for c in x]])/255
                bank,_=rank.study.estimate(x[:192],y[:192],x[192:288],y[192:288],nets[scene%3],prior.SEED,scene,True)
                power=np.maximum(y[:192]**2-prior.fit.predict(x[:192],bank[0],'rss')**2,0)
                fy=np.sqrt(np.maximum(y[:192]**2-rank.study.floor.floor_power(x[:192],power,x[:192]),0))
                pool=bank+list(prior.alternate(bank,x[:192],fy))[1:]
                bg=rank.study.floor.floor_power(x[:192],power,x[192:])
                pred=np.array([np.sqrt(prior.fit.predict(x[192:],p,'rss')**2+bg) for p in pool])
                errors=(pred-y[192:])**2
                old=ref[scene,layout]
                first=np.array(old['losses'])
                np.testing.assert_allclose(first,errors[:,:96].mean(1),rtol=1e-10,atol=1e-13)
                second=errors[:,96:].mean(1)
                if export_candidates:
                    result.append(dict(scene=scene,source=old['source'],layout=layout,first=first,second=second,
                                       features=rank.features(pool,x[192:288],y[192:288]),hits=np.array(old['hits'])))
                    continue
                orders=ordered_lists(first)
                hits=np.array(old['hits'])[:,0]
                assert all(sorted(v)==list(range(49)) for v in orders.values())
                scores={}
                for key,order in orders.items():
                    scores[key]=[]
                    for k in budgets:
                        ids=np.array(order[:k])
                        chosen=ids[np.argmin(first[ids]+second[ids])]
                        scores[key].append([int(hits[chosen]),int(max(hits[ids]))])
                result.append(dict(scene=scene,source=old['source'],layout=layout,scores=scores,
                                   random_oracle=[random_ceiling(hits,orders['error'][0],k) for k in budgets]))
    return result


def run():
    out=Path(tempfile.mkdtemp(prefix='shortlist-',dir=prior.root))
    plan=dict(source='slope-split-5nxscdpd',budgets=budgets,primary='offcenter top four by original loss: oracle and realized 10 Hz recovery after adding 96 disjoint withheld bins',
              controls='shared winning candidate first; alternate families by count (unchanged fit neutral, available at end if not winner); analytic random fill; unpruned same-second-measurement reranker',
              cost='all 48 attempted fits already performed. This only limits second-pass scoring. New bins share a waveform and may overlap STFT windows. Full-spectrogram normalization is inherited.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as executor:
        rows=sum(executor.map(chunk,[list(range(i,30,4)) for i in range(4)]),[])
    (out/'results.json').write_text(json.dumps(rows))
    assert len(rows)==len({(r['scene'],r['layout']) for r in rows})==180
    summary={}
    for layout in prior.query.layouts:
        g=[r for r in rows if r['layout']==layout]
        summary[layout]={key:np.sum([r['scores'][key] for r in g],axis=0).tolist() for key in ('error','balanced')}
        summary[layout]['random_oracle']=np.sum([r['random_oracle'] for r in g],axis=0).tolist()
        print(layout,summary[layout],flush=True)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out)


if __name__=='__main__':
    run()
