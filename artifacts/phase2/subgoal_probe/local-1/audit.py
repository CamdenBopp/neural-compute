"""Check local outcomes against historical targets and independently replay them."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import numpy as np

out = Path(__file__).resolve().parent
origin = out.parents[1] / 'exposure_training' / 'controlled-1'

def result(regs, action):
    op, left, right = action
    a,b = regs[left],regs[right]
    if op == 0: return .5*(a+b)
    if op == 1: return a*b
    if op == 2: return np.sin(a*np.pi)
    if op == 3: return np.exp(-3*(1+a))
    if op == 4:
        assert len(regs)>2
        return regs[-2] if len(regs)>3 else regs[0]
    assert op == 5
    return a

totals = defaultdict(Counter)
actors = json.loads((origin/'plan.json').read_text())['actors']
for actor in actors:
    data = json.loads((out/(actor['id']+'.json')).read_text())
    previous = json.loads((out.parent/'frozen-1'/(actor['id']+'.json')).read_text())
    targets = [c for c in previous['cases'] if c['mode']=='final']
    first = {(c['task'], c['mode']): c for c in previous['cases']}
    records = {(r['task'],r['step'],r['mode']): r for r in data['records']}
    assert len(targets)==58 and len(records)==len(data['records'])==3*sum(len(c['target']) for c in targets)
    for idx, c in enumerate(targets):
        rng = np.random.default_rng([29001,actor['seed'],1,idx])
        rng.uniform(-.75,.75,(16,2))
        x = rng.uniform(-.75,.75,(512,2))
        regs = [*x.T]
        for i, ref in enumerate(c['target']):
            target = result(regs,ref)
            position = 'first' if i==0 else 'last' if i==len(c['target'])-1 else 'interior'
            for mode in ('final','next','shuffled'):
                r = records[idx,i,mode]
                assert r['ref']==ref and len(c['target'])==r['length']
                if i==0:
                    assert r['raw']==first[idx,'oracle' if mode=='next' else mode]['actions'][0]
                if position=='last' and mode=='next':
                    assert all(r[k]==records[idx,i,'final'][k] for k in ('raw','forced'))
                for arm in ('forced','raw'):
                    err = float(np.max(np.abs(result(regs,r[arm])-target)))
                    assert abs(err-r[arm+'_error'])<1e-12
                raw,forced=r['raw'],r['forced']
                assert forced[0]==ref[0]
                opcode=raw[0]==ref[0]
                operands=(sorted(forced[1:])==sorted(ref[1:]) if ref[0]<2 else forced[1]==ref[1])
                counts=dict(n=1,opcode=int(opcode),operands=int(operands),joint=int(opcode and operands),
                            raw_numeric=int(r['raw_error']<=1e-5),forced_numeric=int(r['forced_error']<=1e-5),
                            undo=int(raw[0]==4),stop=int(raw[0]==5))
                totals[position+' '+mode].update(counts)
            regs.append(target)
(out/'audit.json').write_text(json.dumps(totals,indent=2)+'\n')
for name, counts in totals.items(): print(name,dict(counts))
