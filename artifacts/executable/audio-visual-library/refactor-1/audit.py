"""Check matched generation and acceptance, then run accepted programs on new messages."""
from pathlib import Path
import json
import numpy as np
from executable.runtime import execute
from executable.topology_transfer import messages
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
jobs={j['spec']['seed']:j for j in read(out/'plan.json')['jobs']}
rows=read(out/'comparison.json')
assert len(rows)==len(jobs)*(1+sum(a['passed'] for a in read(out/'source-gate.json').values()))
assert len({(r['arm'],r['seed']) for r in rows})==len(rows)
for row in rows:
    arm,seed=row['arm'],row['seed']
    j=jobs[seed]
    spec=j['spec']
    trial=Path(row['trial'])
    d=trial/'attempt-0'
    src=out.parent/'pilot-1/related.c' if arm=='original' else out/f'audio-check-{arm}/candidate.c'
    chat=messages(spec,'neutral-variable')
    chat[1]['content']+='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+src.read_text()+'\n```\n'
    assert read(d/'messages.json')==chat and read(trial/'spec.json')==spec
    g=read(d/'generation.json')
    assert g['adapter'] is None and g['temperature']==0 and g['seed']==98001 and g['max_tokens']==3600
    assert g['generated_token_ids']==list(map(int,(d/'response.partial.txt.token_ids.jsonl').read_text().splitlines()))
    manifest=read(trial/'evaluation_manifest.json')
    assert manifest['development']==j['dev'] and manifest['sealed']==j['sealed']
    decoded=[]
    for phase,group in [('development',j['dev']),('sealed',j['sealed'])]:
        for i,msg in enumerate(group):
            p=d/f'{phase}-{i}'
            if p.exists():
                v=verify(p,spec,msg,read(p/'result.json'))
                assert v['passed']==read(p/'verification.json')['passed']
                decoded.append(v['passed'])
    assert row['passed']==(len(decoded)==6 and all(decoded))
    row.update(acceptance_checks=decoded,context_tokens=g['prompt_tokens'],generated_tokens=g['generated_tokens'],extra_checks=[])
    if row['passed']:
        rng=np.random.default_rng([815183,seed])
        for i,n in enumerate([3,7,13,j['bound']]):
            while True:
                msg=''.join(rng.choice(list('ABCD'),n))
                if msg not in j['dev']+j['sealed']:break
            p=out/'stress'/arm/str(seed)/str(i)
            v=verify(p,spec,msg,execute(d/'program.wasm',msg,p,seed=seed))
            (p/'verification.json').write_text(json.dumps(v)+'\n')
            row['extra_checks'].append(v['passed'])
(out/'audit.json').write_text(json.dumps(rows,indent=2)+'\n')
