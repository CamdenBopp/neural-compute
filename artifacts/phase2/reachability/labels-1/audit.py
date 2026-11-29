from collections import Counter, defaultdict
from pathlib import Path
import json
import numpy as np
from phase2.control_tasks import task_splits,legal_training_prefix
from phase2.guided_search import actions

out=Path(__file__).resolve().parent
def read(path): return json.loads(path.read_text())
def evaluate(nodes,x,index=-1):
    regs=list(x.T)
    for op,l,r in nodes:
        a,b=regs[l],regs[r]
        if op==0: v=(a+b)*.5
        elif op==1: v=a*b
        elif op==2: v=np.sin(a*np.pi)
        else:
            assert op==3
            v=np.exp(-3*(1+a))
        regs.append(v)
    return regs[index]
split=task_splits('free')
points=np.random.default_rng(768416).uniform(-.75,.75,(1024,2))
def key(nodes):return evaluate(nodes,points).round(9).tobytes()
goals={key(nodes):i for i,nodes in enumerate(split['training'])}
legal={()}
endings=defaultdict(list)
for depth in range(3):
    for prefix in [p for p in legal if len(p)==depth]:
        for a in actions(2+depth):
            child=prefix+(a,)
            if legal_training_prefix(child,split['held_semantic_ids']):
                legal.add(child)
                idx=goals.get(key(child))
                if idx is not None: endings[idx].append(child)
total=Counter()
for idx,target in enumerate(split['training']):
    for i,ref in enumerate(target):
        prefix=target[:i]
        successors=[p for p in legal if len(p)==i+1 and p[:i]==prefix]
        witnesses=[p for p in endings[idx] if len(p)>i and p[:i]==prefix]
        shortest=min(map(len,witnesses))
        total.update(rows=len(successors),imitation=1,reachable=len({p[:i+1] for p in witnesses}),
                     shortest=len({p[:i+1] for p in witnesses if len(p)==shortest}))
counts=read(out/'labels.json')
assert [total[k] for k in ('imitation','reachable','shortest')]==counts['positive']
assert counts['rows']==total['rows'] and len(legal)==counts['prefixes']
wins=defaultdict(set)
perseed={}
for seed in (101,202,303):
    for i in range(58):
        old=out.parents[1]/'guided_search'/'attribution-1'/f'frequency-{seed}'/f'combinations-{i}.json'
        b=read(old)['budgets']
        for k,v in b.items():
            if v['query_success']: wins['frequency',k].add((seed,i))
    for mode in ('reachable','shortest','imitation'):
        rows=read(out/f'{mode}-{seed}.json')
        assert len(rows)==58
        for i,r in enumerate(rows):
            target=split['combinations'][i]
            assert r['task']==i and tuple(map(tuple,r['target']))==target
            rng=np.random.default_rng([29001,seed,1,i])
            x=rng.uniform(-.75,.75,(16,2))
            q=rng.uniform(-.75,.75,(512,2))
            for k,b in r['budgets'].items():
                if b['support_match']:
                    def err(points):return np.max(np.abs(evaluate(target,points)-evaluate(b['nodes'],points,b['output_register'])))
                    assert err(x)<=1e-7 and abs(err(q)-b['query_error'])<1e-12 and b['native_primitive_calls']<=int(k)
                    if err(q)<=1e-5:wins[mode,k].add((seed,i))
                else:assert b['query_error'] is None and b['native_primitive_calls']==int(k)
        perseed[mode,seed]=sum(s==seed for s,i in wins[mode,'256'])
result={mode:dict(b64=len(wins[mode,'64']),b256=len(wins[mode,'256']),
                  seeds=[sum(s==seed for s,i in wins[mode,'256']) for seed in (101,202,303)],
                  unique_vs_imitation=len(wins[mode,'256']-wins['imitation','256']),
                  lost_vs_imitation=len(wins['imitation','256']-wins[mode,'256'])) for mode in ('imitation','reachable','shortest','frequency')}
(out/'audit.json').write_text(json.dumps(dict(label_audit=total,results=result),indent=2)+'\n')
print(result)
