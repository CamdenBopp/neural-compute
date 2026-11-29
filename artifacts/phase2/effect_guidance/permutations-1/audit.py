from collections import Counter,defaultdict
import json
from pathlib import Path
import numpy as np

out=Path(__file__).resolve().parent
def result(nodes,x,output):
    r=list(x.T)
    for op,l,k in nodes:
        a,b=r[l],r[k]
        if op==0: y=(a+b)*.5
        elif op==1: y=a*b
        elif op==2: y=np.sin(np.pi*a)
        else:
            assert op==3
            y=np.exp(-3*(1+a))
        r.append(y)
    return r[output]

summary=defaultdict(Counter)
solved=defaultdict(set)
for base in ('imitation','frequency'):
    for variant in ('aligned','shuffle0','shuffle1','shuffle2','shuffle3'):
        arm=f'{base}-{variant}'
        for seed in (101,202,303):
            rows=json.loads((out/f'{arm}-{seed}.json').read_text())
            assert len(rows)==58
            for idx,row in enumerate(rows):
                assert row['task']==idx
                rng=np.random.default_rng([29001,seed,1,idx])
                x=rng.uniform(-.75,.75,(16,2))
                q=rng.uniform(-.75,.75,(512,2))
                summary[arm]['effects']+=row['effect_predictions']
                for budget,b in row['budgets'].items():
                    assert 0<=b['native_primitive_calls']<=int(budget)
                    if b['support_match']:
                        def err(coords):
                            return float(np.max(np.abs(result(b['nodes'],coords,b['output_register'])-result(row['target'],coords,-1))))
                        assert err(x)<=1e-7 and abs(err(q)-b['query_error'])<1e-12
                        if err(q)<=1e-5:
                            summary[arm][budget]+=1
                            if budget=='256': solved[arm].add((idx,seed))
                    else: assert b['query_error'] is None and b['native_primitive_calls']==int(budget)
        if variant!='aligned':
            aligned=solved[f'{base}-aligned']
            summary[arm].update(aligned_only=len(aligned-solved[arm]), shuffled_only=len(solved[arm]-aligned))
(out/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
print(dict(summary))
