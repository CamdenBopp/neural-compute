"""Reassemble prompts and independently decode archived outputs."""
from pathlib import Path
import json
from executable.topology_transfer import messages
from executable.topology_verifier import verify
out=Path(__file__).resolve().parent
pilot=out.parent/'pilot-1'
def read(p):return json.loads(p.read_text())
jobs=read(out/'plan.json')['jobs']
prototypes=read(out.parent/'selection-1'/'plan.json')[:2]
records=read(out/'comparison.json')
assert len(records)==6 and len({(r['seed'],r['arm']) for r in records})==6
checked=[]
for r in records:
    i=next(i for i,j in enumerate(jobs) if j['spec']['seed']==r['seed'])
    j=jobs[i]
    spec=j['spec']
    assert sorted(map(len,spec['codebook'].values()))==[3,3,4,5]
    chat=messages(spec,'neutral-variable')
    if r['arm']=='selected':
        d=out/f"lookup-{r['seed']}"
        t=prototypes[i]
        lookup=read(d/'messages.json')
        assert lookup[0]==t['chat'][0] and lookup[1]['content']=='Current task:\n'+chat[1]['content']+'\n\nAvailable routines:'+t['chat'][1]['content'].split('\n\nAvailable routines:')[-1]
        choice=read(d/'generation.json')['text'].strip()
        assert r['source']==dict(zip('AB',t['names'])).get(choice,'none')
    else:assert r['source']==r['arm']
    if r['source']!='none':
        chat[1]['content']+='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+(pilot/(r['source']+'.c')).read_text()+'\n```\n'
    trial=out/r['arm']/str(r['seed'])
    attempt=trial/'attempt-0'
    assert read(attempt/'messages.json')==chat and read(trial/'spec.json')==spec
    manifest=read(trial/'evaluation_manifest.json')
    assert manifest['development']==j['dev'] and manifest['sealed']==j['sealed']
    g=read(attempt/'generation.json')
    assert g['adapter'] is None and g['temperature']==0 and g['seed']==98001 and g['max_tokens']==3600
    assert g['generated_token_ids']==[int(s) for s in (attempt/'response.partial.txt.token_ids.jsonl').read_text().splitlines()]
    trials=[]
    for name,labels in [('development',j['dev']),('sealed',j['sealed'])]:
        for k,msg in enumerate(labels):
            d=attempt/f'{name}-{k}'
            if not d.exists():continue
            passed=verify(d,spec,msg,read(d/'result.json'))['passed']
            assert passed==read(d/'verification.json')['passed']
            trials.append(passed)
    assert r['passed']==(len(trials)==6 and all(trials))
    checked.append(dict(**r,verdicts=trials,generated_tokens=g['generated_tokens']))
(out/'audit.json').write_text(json.dumps(checked,indent=2)+'\n')
