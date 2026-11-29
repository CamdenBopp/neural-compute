import json
from collections import Counter
from pathlib import Path
from executable.topology_verifier import verify
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
plan=read(out/'plan.json')
results=read(out/'results.json')
rows=[]
def stage(metrics):
    a=metrics['attempts'][0]
    if metrics['success']:return 'verified'
    if a['feedback'].get('error'):return 'parse/interface'
    if not a['feedback'].get('compilation',{}).get('ok'):return 'compilation'
    return 'sealed' if a['development_passed'] else 'development'
for j,r in zip(plan['jobs'],results,strict=True):
    s=j['spec'];seed=s['seed'];trial=out/j['split']/str(seed);a=trial/'attempt-0'
    assert (r['seed'],r['split'])==(seed,j['split'])
    metrics=read(trial/'metrics.json')
    parent=Path(j['parent']); original=read(parent/'metrics.json')
    assert not original['success'] and read(a/'messages.json')==j['chat']
    assert j['chat'][:2]==read(parent/'attempt-0/messages.json') and j['chat'][-2]['content']==read(parent/'attempt-0/generation.json')['text']
    g=read(a/'generation.json')
    assert g['seed']==98001 and g['temperature']==0 and g['adapter'] is None and g['max_tokens']==3600
    assert g['generated_token_ids']==list(map(int,(a/'response.partial.txt.token_ids.jsonl').read_text().splitlines()))
    checks=[]
    for phase,key in [('development','dev'),('sealed','sealed')]:
        for i,msg in enumerate(j[key]):
            d=a/f'{phase}-{i}'
            if d.exists():
                v=verify(d,s,msg,read(d/'result.json'))
                assert v['passed']==read(d/'verification.json')['passed']
                checks.append(v['passed'])
    assert r['passed']==(len(checks)==6 and all(checks))
    rows.append(dict(seed=seed,split=j['split'],initial=stage(original),repair=stage(metrics),checks=checks,declared_success=r['passed'],
                     errors=[v['verification'].get('error') for v in metrics['attempts'][0]['feedback'].get('development',[])]))
summary=Counter(r['initial']+' -> '+r['repair'] for r in rows)
(out/'audit.json').write_text(json.dumps(dict(transitions=summary,rows=rows),indent=2)+'\n')
print(summary)
