import json
from pathlib import Path
from executable.topology_verifier import verify
from executable.topology_transfer import messages
from run import parse,bind

out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
plan=read(out/'plan.json'); rows=read(out/'comparison.json')
assert len(rows)==16 and len({(r['seed'],r['arm']) for r in rows})==16
jobs={j['spec']['seed']:j for j in plan['jobs']}
template=(out.parent/'refactor-1/explicit-loop/template.c').read_text()
for row in rows:
    seed=row['seed']
    s=jobs[seed]['spec']
    d=out/row['arm']/str(seed)
    g=read(d/'generation.json')
    assert g['adapter'] is None and g['seed']==98001 and g['temperature']==0 and g['max_tokens']==256
    assert g['generated_token_ids']==[int(v) for v in (d/'response.txt.token_ids.jsonl').read_text().splitlines()]
    prompt=read(d/'messages.json')[1]['content']
    plain=messages(s,'neutral-variable')[1]['content']
    assert prompt==plain if row['arm']=='request' else prompt.startswith(plain+'\nPrevious verified audio program') and template in prompt
    if row.get('parse_error'):continue
    v=parse(g['text'])
    assert bind(template,v)==(d/'candidate.c').read_text()
    exact=(v['words']==s['codebook'] and [v[k] for k in ('signal_ms','bit_gap_ms','symbol_gap_ms')]==[s[k] for k in ('bit_ms','bit_gap_ms','symbol_gap_ms')])
    assert exact==row['exact']
    checks=[]
    for phase,key in [('development','dev'),('sealed','sealed')]:
        for i,msg in enumerate(jobs[seed][key]):
            p=d/f'{phase}-{i}'
            if p.exists():
                decoded=verify(p,s,msg,read(p/'result.json'))
                assert decoded['passed']==read(p/'verification.json')['passed']
                checks.append(decoded['passed'])
    assert checks==row['checks'] and row['passed']==(len(checks)==6 and all(checks))
stats={}
for arm in plan['arms']:
    for new in (False,True):
        group=[r for r in rows if r['arm']==arm and r['new']==new]
        stats[f'{arm}-'+('fresh' if new else 'previous')]=dict(n=len(group),exact=sum(r['exact'] for r in group),passed=sum(r['passed'] for r in group),decoded=sum(sum(r['checks']) for r in group))
(out/'audit.json').write_text(json.dumps(stats,indent=2)+'\n')
print(stats)
