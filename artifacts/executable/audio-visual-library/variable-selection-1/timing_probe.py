"""Post-hoc native timing substitution; score development messages only."""
from pathlib import Path
import json,re
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
from executable.runtime import execute
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
backend=Path(read(out.parent/'pilot-1/plan.json')['backend']).read_text()
rows=[]
for job in read(out/'plan.json')['jobs']:
    s=job['spec']
    source=(out/'selected'/str(s['seed'])/'attempt-0/candidate.c').read_text()
    def bind(m):
        gap=s['bit_gap_ms'] if m[1]=='29' else s['symbol_gap_ms']
        return f"cursor, {s['bit_ms']}, {gap})"
    fixed,n=re.subn(r'cursor, 53, (29|83)\)',bind,source)
    d=out/'native-timing-probe'/str(s['seed'])
    assert not d.exists() and n and fixed!=source
    compiled=compile_candidate(fixed,'c',d,s,backend)
    assert compiled['ok']
    checks=[]
    for i,msg in enumerate(job['dev']):
        p=d/f'dev-{i}'
        v=verify(p,s,msg,execute(d/'program.wasm',msg,p,seed=s['seed']))
        (p/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
        checks.append(dict(passed=v['passed'],error=v.get('error')))
    rows.append(dict(seed=s['seed'],calls_rebound=n,development=checks))
(out/'timing-diagnostic.json').write_text(json.dumps(rows,indent=2)+'\n')
