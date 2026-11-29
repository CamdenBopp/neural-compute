"""Audit the full acquisition batch without publishing or changing model weights."""
import json
from pathlib import Path
from executable.controller_transfer import MODEL,sha
from executable.topology_verifier import verify
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
plan=read(out/'plan.json'); records=read(out/'results.json')
assert len(records)==len(plan['jobs'])==12
seen=set()
details=[]
for j,r in zip(plan['jobs'],records,strict=True):
    s=j['spec'];seed=s['seed']
    assert seed==r['seed'] and j['split']==r['split']
    key=tuple(s['codebook'][c] for c in 'ABCD');assert key not in seen;seen.add(key)
    d=out/j['split']/str(seed)
    a=d/'attempt-0'
    g=read(a/'generation.json')
    assert g['adapter'] is None and g['temperature']==0 and g['max_tokens']==3600 and g['seed']==98001 and g['model_revision']==read(MODEL)['revision']
    assert read(a/'messages.json')==j['chat'] and read(d/'spec.json')==s
    assert g['generated_token_ids']==list(map(int,(a/'response.partial.txt.token_ids.jsonl').read_text().splitlines()))
    metrics=read(d/'metrics.json'); assert len(metrics['attempts'])==1
    feedback=metrics['attempts'][0]['feedback']
    checks=[]
    for phase,k in [('development','dev'),('sealed','sealed')]:
        for i,msg in enumerate(j[k]):
            p=a/f'{phase}-{i}'
            if p.exists():
                v=verify(p,s,msg,read(p/'result.json'))
                assert v['passed']==read(p/'verification.json')['passed']
                checks.append(v['passed'])
    assert r['passed']==(len(checks)==6 and all(checks))
    if r['passed']:
        assert len(r['extra'])==5
        for i,ok in enumerate(r['extra']):
            p=d/'stress'/str(i)
            old=read(p/'verification.json');msg=old['expected']
            assert msg not in j['dev']+j['sealed'] and verify(p,s,msg,read(p/'result.json'))['passed']==ok
    details.append(dict(seed=seed,split=j['split'],passed=r['passed'],extra=r['extra'],qualified=r['passed'] and all(r['extra']),
                        stage='verified' if r['passed'] else 'parse/interface' if 'error' in feedback else 'compilation' if not feedback.get('compilation',{}).get('ok') else 'media',
                        source_sha=sha(a/'candidate.c') if (a/'candidate.c').exists() else None))
summary={k:sum(d['qualified'] for d in details if d['split']==k) for k in ('train','valid')}
(out/'audit.json').write_text(json.dumps(dict(qualified=summary,details=details),indent=2)+'\n')
print(summary)
