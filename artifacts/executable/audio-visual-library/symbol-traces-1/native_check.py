"""Counterfactual trailing-pulse correction on copies, using public task values."""
from pathlib import Path
import json,re
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
parent=out.parent/'two-stage-1'
jobs={j['spec']['seed']:j for j in read(parent/'plan.json')['jobs']}
backend=Path(read(out.parent/'pilot-1/plan.json')['backend']).read_text()
rows=[]
for row in read(out/'audit.json'):
    if row['accepted']:continue
    seed=row['seed'];j=jobs[seed];s=j['spec']
    trial=parent/row['arm']/str(seed)
    src=(trial/'attempt-0/candidate.c').read_text()
    edits={}
    for label,w in s['codebook'].items():
        observed,=row['single'][label]
        if observed==w:continue
        assert observed==w+'0' or w==observed+'0'
        branch=re.search(r"if \(c == '"+label+r"'\) \{([^{}]*)\}",src)
        body=branch[1]
        pattern=r'(?m)^([ \t]*)cursor = nc_bit_pulse\(([01]) \^ prev_encoded_bit, cursor, (\d+), (\d+)\);\n[ \t]*prev_encoded_bit = \2 \^ prev_encoded_bit;'
        calls=list(re.finditer(pattern,body))
        assert ''.join(c[2] for c in calls)==observed
        last=calls[-1]
        assert int(last[4])==s['symbol_gap_ms']
        if observed==w+'0':
            prior=calls[-2]
            replacement=body[:prior.start(4)]+last[4]+body[prior.end(4):last.start()]+body[last.end():]
            edits[label]='remove final zero and move symbol gap to preceding pulse'
        else:
            extra=last[1]+f"cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, {last[3]}, {last[4]});\n"+last[1]+"prev_encoded_bit = 0 ^ prev_encoded_bit;"
            replacement=body[:last.start(4)]+str(s['bit_gap_ms'])+body[last.end(4):last.end()]+"\n"+extra+body[last.end():]
            edits[label]='append final zero and move symbol gap to new final pulse'
        src=src[:branch.start(1)]+replacement+src[branch.end(1):]
    d=out/'native-check'/f"{row['arm']}-{seed}"
    assert compile_candidate(src,'c',d,s,backend)['ok']
    checks=[]
    for i,msg in enumerate(j['dev']):
        p=d/f'dev-{i}'
        v=verify(p,s,msg,execute(d/'program.wasm',msg,p,seed=seed))
        (p/'verification.json').write_text(json.dumps(v)+'\n')
        checks.append(v['passed'])
    rows.append(dict(parent=row['arm'],seed=seed,edits=edits,development=checks))
(out/'native-check.json').write_text(json.dumps(rows,indent=2)+'\n')
print(rows)
