"""Post-hoc diagnostic, never a source of neural training targets."""
from pathlib import Path
import json
import re
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
parent=out.parent/'base-audio-acquisition-1'
def read(p):return json.loads(p.read_text())
plan=read(parent/'plan.json')
backend=Path(plan['backend'])
assert sha(backend)==plan['backend_sha']
signal=re.compile(r'(?m)^(\s*)(\w+) = nc_bit_pulse\(encoded_bit, \2, (\d+), (\d+)\);')
silence=re.compile(r'(?m)^([ \t]*)(\w+) = nc_bit_pulse\(0, \2, 0, (\d+)\);')
rows=[]
for j in plan['jobs']:
    s=j['spec'];seed=s['seed'];attempt=parent/j['split']/str(seed)/'attempt-0'
    source=(attempt/'candidate.c').read_text()
    pulses=list(signal.finditer(source));gaps=list(silence.finditer(source))
    row=dict(seed=seed,source_sha=sha(attempt/'candidate.c'),applied=False)
    if len(pulses)==1 and gaps:
        short=int(pulses[0][4]) or int(gaps[0][3])
        long=int(gaps[-1][3])
        assert 0<short<long and 'codeword[j]' in source
        def merged(m):
            return f'{m[1]}{m[2]} = nc_bit_pulse(encoded_bit, {m[2]}, {m[3]}, codeword[j + 1] ? {short} : {long});'
        changed=signal.sub(merged,source)
        changed=silence.sub(r'\1;',changed)
        d=out/str(seed)
        cr=compile_candidate(changed,'c',d,s,backend.read_text())
        checks=[]
        if cr['ok']:
            for i,msg in enumerate(j['dev']):
                p=d/f'dev-{i}'
                verdict=verify(p,s,msg,execute(d/'program.wasm',msg,p,seed=seed))
                (p/'verification.json').write_text(json.dumps(verdict)+'\n')
                checks.append(dict(passed=verdict['passed'],error=verdict.get('error')))
        row.update(applied=True,compiled=cr['ok'],gaps=[short,long],checks=checks,passed=len(checks)==2 and all(v['passed'] for v in checks))
    else:row['scope']='No unique encoded-bit call plus explicit zero-signal silence call; left unmodified.'
    rows.append(row)
(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
print([(r['seed'],r.get('passed')) for r in rows])
