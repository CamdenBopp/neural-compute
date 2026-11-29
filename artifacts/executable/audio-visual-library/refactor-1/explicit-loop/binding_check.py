"""Developer-supplied parameter-binding ceiling on development examples."""
import json
from pathlib import Path
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
from executable.runtime import execute
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
plan=read(out.parent.parent/'pilot-1/plan.json')
original=(out/'template.c').read_text()
results=[]
for job in read(out.parent/'plan.json')['jobs']:
    s=job['spec']
    old='"1001", "0001", "1011", "1111"'
    new=', '.join(json.dumps(s['codebook'][c]) for c in 'ABCD')
    before='signal_ms = 53, bit_gap_ms = 29, symbol_gap_ms = 83'
    after=f"signal_ms = {s['bit_ms']}, bit_gap_ms = {s['bit_gap_ms']}, symbol_gap_ms = {s['symbol_gap_ms']}"
    assert original.count(old)==original.count(before)==1
    candidate=original.replace(old,new).replace(before,after)
    d=out/'native-binding'/str(s['seed'])
    assert compile_candidate(candidate,'c',d,s,Path(plan['backend']).read_text())['ok']
    checks=[]
    for i,msg in enumerate(job['dev']):
        p=d/f'dev-{i}'
        verdict=verify(p,s,msg,execute(d/'program.wasm',msg,p,seed=s['seed']))
        (p/'verification.json').write_text(json.dumps(verdict)+'\n')
        checks.append(verdict['passed'])
    results.append(dict(seed=s['seed'],checks=checks))
(out/'native-binding.json').write_text(json.dumps(results,indent=2)+'\n')
