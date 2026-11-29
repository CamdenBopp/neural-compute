from pathlib import Path
import json
from collections import Counter,defaultdict
import numpy as np

out=Path(__file__).resolve().parent
historical=out.parents[1]/'guided_search'
def read(path):
    return json.loads(path.read_text())

def execute(nodes, x, output):
    registers=list(x.T)
    for op,left,right in nodes:
        a,b=registers[left], registers[right]
        if op==0: v=.5*(a+b)
        elif op==1: v=a*b
        elif op==2: v=np.sin(a*np.pi)
        else:
            assert op==3
            v=np.exp(-3*(1+a))
        registers.append(v)
    return registers[output]

totals=defaultdict(Counter)
wins=defaultdict(set)
for seed in (101,202,303):
    for method in ('mixed','imitation','residual'):
        rows=read(out/f'{method}-{seed}.json')
        assert len(rows)==58
        for idx,row in enumerate(rows):
            assert row['task']==idx
            old=read(historical/'frozen-1'/f'residual-{seed}'/f'combinations-{idx}.json')
            assert row['target']==old['target_nodes']
            rng=np.random.default_rng([29001,seed,1,idx])
            support=rng.uniform(-.75,.75,(16,2))
            query=rng.uniform(-.75,.75,(512,2))
            totals[method]['predicted_effects']+=row['predicted_candidate_effects']
            for budget,b in row['budgets'].items():
                if method=='residual':
                    assert all(b[k]==old['budgets'][budget][k] for k in b if k!='query_error')
                assert b['native_primitive_calls']<=int(budget)
                if b['support_match']:
                    def err(x):
                        return np.max(np.abs(execute(row['target'],x,-1)-execute(b['nodes'],x,b['output_register'])))
                    assert err(support)<=1e-7 and abs(err(query)-b['query_error'])<1e-12
                    if err(query)<=1e-5:
                        totals[method][budget]+=1
                        if budget=='256': wins[method].add((seed,idx))
                else: assert b['query_error'] is None and b['native_primitive_calls']==int(budget)
        totals[method][str(seed)]=sum(s==seed for s,i in wins[method])
intersection=wins['mixed'] & wins['imitation']
summary=dict(counts=totals,both=len(intersection),mixed_only=len(wins['mixed']-intersection),
             imitation_only=len(wins['imitation']-intersection),neither=174-len(wins['mixed']|wins['imitation']))
(out/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary)
