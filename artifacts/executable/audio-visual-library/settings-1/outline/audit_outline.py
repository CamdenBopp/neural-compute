import json
import sys
from pathlib import Path
from collections import Counter
from executable.topology_verifier import verify
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent))
from run import read,parse,bind
jobs={j['spec']['seed']:j for j in read(out.parent/'plan.json')['jobs']}
template=(out.parent.parent/'refactor-1/explicit-loop/template.c').read_text()
suffix=read(out/'plan.json')['suffix']
counts={}
rows=read(out/'comparison.json')
assert len({(r['seed'],r['arm']) for r in rows})==len(rows)==16
for r in rows:
    arm=r['arm']; seed=r['seed']; j=jobs[seed]; s=j['spec']
    d=out/arm/str(seed)
    base=out.parent/arm/str(seed)
    c=counts.setdefault(arm,Counter())
    old=read(base/'messages.json')
    old[1]['content']+=suffix
    assert old==read(d/'messages.json')
    first=read(base/'generation.json')
    original=json.loads(first['text'])
    assert set(original)==set('ABCD')
    c['initial_codebook_exact']+=original==s['codebook']
    g=read(d/'generation.json')
    assert all(g[k]==first[k] for k in ('model_revision','adapter','seed','temperature','max_tokens','chat_template_sha256'))
    assert g['generated_token_ids']==list(map(int,(d/'response.txt.token_ids.jsonl').read_text().splitlines()))
    try:v=parse(g['text'])
    except (ValueError,TypeError):
        assert 'error' in r
        continue
    c['valid_settings']+=1
    assert bind(template,v)==(d/'candidate.c').read_text()
    for k,expected in [('words',s['codebook']),('signal_ms',s['bit_ms']),('bit_gap_ms',s['bit_gap_ms']),('symbol_gap_ms',s['symbol_gap_ms'])]:
        assert (v[k]==expected)==r['fields'][k]
        c[k]+=v[k]==expected
    assert all(r['fields'].values())==r['exact']
    checks=[]
    for phase,key in [('development','dev'),('sealed','sealed')]:
        for i,msg in enumerate(j[key]):
            p=d/f'{phase}-{i}'
            if p.exists():
                verdict=verify(p,s,msg,read(p/'result.json'))
                assert verdict['passed']==read(p/'verification.json')['passed']
                checks.append(verdict['passed'])
    assert checks==r['checks'] and r['passed']==(len(checks)==6 and all(checks))
    c['passed']+=r['passed']
    c['decoded_checks']+=sum(checks)
(out/'audit.json').write_text(json.dumps(counts,indent=2)+'\n')
print(counts)
