"""Fresh-message checks, applied only after primary scores have been frozen."""
import json
from pathlib import Path
import sys
import numpy as np
from executable.runtime import execute
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
plan=read(out/'plan.json')
if sys.argv[1]=='prepare':
    cases={}
    for job in plan['jobs']:
        seed=job['spec']['seed']
        rng=np.random.default_rng([84519,seed])
        seen=set(job['dev']+job['sealed'])
        msgs=[]
        for n in [3,5,7,11,16,job['bound']]:
            while True:
                msg=''.join(rng.choice(list('ABCD'),n))
                if msg not in seen:break
            msgs.append(msg)
            seen.add(msg)
        cases[str(seed)]=msgs
    with (out/'stress-plan.json').open('x') as stream:json.dump(cases,stream,indent=2)
else:
    assert read(out/'status.json')['state']=='complete'
    cases=read(out/'stress-plan.json')
    rows=[]
    for row in read(out/'audit.json'):
        if not row['accepted']:continue
        seed=row['seed']
        trial=out/row['arm']/str(seed)
        spec=read(trial/'spec.json')
        results=[]
        for i,msg in enumerate(cases[str(seed)]):
            target=out/'fresh-checks'/row['arm']/str(seed)/str(i)
            execution=execute(trial/'attempt-0/program.wasm',msg,target,seed=seed)
            verdict=verify(target,spec,msg,execution)
            (target/'verification.json').write_text(json.dumps(verdict,indent=2)+'\n')
            results.append(verdict['passed'])
        rows.append(dict(arm=row['arm'],seed=seed,checks=results))
    (out/'stress-results.json').write_text(json.dumps(rows,indent=2)+'\n')
