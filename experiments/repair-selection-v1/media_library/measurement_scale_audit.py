"""Check whether normalization alone explains the within-scene rank reward."""
import argparse
import json
from pathlib import Path

import numpy as np

from . import measurement_nominations as study


def summarize(out):
    plan=json.loads((out/'protocol.json').read_text())
    sets=[list(study.load(study.prior.root/plan[key])) for key in ('train','test')]
    report={}
    for direction,(train,test) in enumerate((sets,sets[::-1])):
        groups={k:[] for k in ('raw','standardized','rank','shuffled_rank')}
        rng=np.random.default_rng(402518)
        for r in train:
            y=-r['second']
            rank=study.percentile(y)
            for k,target in [('raw',y),('standardized',(y-y.mean())/max(y.std(),1e-12)),('rank',rank),('shuffled_rank',rng.permutation(rank))]:
                groups[k].append(dict(x=r['x'],h=target[:,None]))
        weights={k:study.prior.rank.fit(g,slice(None)) for k,g in groups.items()}
        results={}
        for layout in ('parallel','offcenter','near'):
            paired=[]
            for r in test:
                if r['layout']!=layout:continue
                first=r['x'][:,-1]
                order=np.argsort(first,kind='stable')
                choices={'error':order[:4]}
                for k,w in weights.items():
                    ranked=np.argsort(-(r['x']@w),kind='stable')
                    choices[k]=np.r_[order[0],ranked[ranked!=order[0]][:3]]
                total=first+r['second']
                scores={k:int(r['hits'][ids[np.argmin(total[ids])],0]) for k,ids in choices.items()}
                paired.append((r['source'],scores))
            results[layout]={k:sum(a[k] for _,a in paired) for k in paired[0][1]}
            diffs=np.array([sum(a['rank']-a['error'] for s,a in paired if s==src) for src in sorted({s for s,_ in paired})])
            ci=np.quantile(np.random.default_rng(9527).choice(diffs,(20000,len(diffs))).mean(1),[.025,.975])
            results[layout]['rank_minus_error_interval_per_eight']=ci.tolist()
        report[['original','reverse'][direction]]=results
    (out/'scale-audit.json').write_text(json.dumps(report,indent=2))
    print(report)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    summarize(p.parse_args().out)
