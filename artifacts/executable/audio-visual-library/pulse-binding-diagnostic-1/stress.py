from pathlib import Path
from itertools import product
import json
import numpy as np
from executable.runtime import execute
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
jobs={j['spec']['seed']:j for j in read(out.parent/'base-audio-acquisition-1/plan.json')['jobs']}
pairs={a+b for a,b in product('ABCD',repeat=2)}
summary=[]
for r in read(out/'results.json'):
    if not r.get('passed'):continue
    seed=r['seed'];j=jobs[seed];s=j['spec']
    rng=np.random.default_rng([81334,seed])
    messages=[]
    for n in (j['bound'],11,7,5):
        while True:
            m=''.join(rng.choice(list('ABCD'),n))
            if m not in j['dev']+j['sealed']+messages:break
        messages.append(m)
    covered={m[i:i+2] for m in messages for i in range(len(m)-1)}
    for missing in sorted(pairs-covered):
        candidate='A'+missing+'B'
        while candidate in j['dev']+j['sealed']+messages:candidate='C'+candidate
        messages.append(candidate)
    covered={m[i:i+2] for m in messages for i in range(len(m)-1)}
    assert covered==pairs
    results=[]
    for i,m in enumerate(messages):
        p=out/str(seed)/'stress'/str(i)
        v=verify(p,s,m,execute(out/str(seed)/'program.wasm',m,p,seed=seed))
        (p/'verification.json').write_text(json.dumps(v)+'\n')
        results.append(v['passed'])
    summary.append(dict(seed=seed,messages=messages,checks=results,pair_coverage=len(covered)))
(out/'stress.json').write_text(json.dumps(summary,indent=2)+'\n')
print(sum(sum(r['checks']) for r in summary),sum(len(r['checks']) for r in summary))
