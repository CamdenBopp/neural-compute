"""Read-only checks of acquisition provenance, paired requests, evaluation and artifacts."""
from collections import defaultdict
import json
from pathlib import Path
from executable.topology_transfer import messages
from executable.topology_verifier import verify
from executable.controller_transfer import MODEL,sha
from executable.runtime import execute

out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
plan=read(out/'plan.json')
assert sha(MODEL)==plan['model_sha256']
assert sha(plan['backend'])==plan['backend_sha256']
model=read(MODEL)
rows=[]
for arm in plan['arms']:
    for job in plan['jobs']:
        spec=job['spec']
        target=out/arm/str(spec['seed'])
        attempt=target/'attempt-0'
        chat=read(attempt/'messages.json')
        original=messages(spec,'neutral-four')
        assert chat[0]==original[0] and chat[1]['content'].startswith(original[1]['content'])
        if arm=='none':assert chat==original
        else:
            source=out/f'{arm}.c'
            assert sha(source)==plan['sources'][arm]['source_sha256']
            assert chat[1]['content'][len(original[1]['content']):]=='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+source.read_text()+'\n```\n'
        generation=read(attempt/'generation.json')
        assert generation['model_revision']==model['revision'] and generation['adapter'] is None
        assert generation['seed']==98001 and generation['temperature']==0 and generation['max_tokens']==3600
        assert generation['generated_token_ids']==[int(s) for s in (attempt/'response.partial.txt.token_ids.jsonl').read_text().splitlines()]
        metrics=read(target/'metrics.json')
        assert metrics['evaluation_policy_id']=='fresh-'+arm+'-audio-source' and len(metrics['attempts'])==1
        assert read(target/'spec.json')==spec
        manifest=read(target/'evaluation_manifest.json')
        assert manifest['development']==job['dev'] and manifest['sealed']==job['sealed']
        record=metrics['attempts'][0]
        dev=[]
        sealed=[]
        for name,messages_to_check,results in [('development',job['dev'],dev),('sealed',job['sealed'],sealed)]:
            for i,message in enumerate(messages_to_check):
                p=attempt/f'{name}-{i}'
                if p.exists():
                    verdict=verify(p,spec,message,read(p/'result.json'))
                    assert verdict['passed']==read(p/'verification.json')['passed']
                    results.append(verdict['passed'])
        assert metrics['success']==(len(dev)==2 and all(dev) and len(sealed)==4 and all(sealed))
        feedback=record['feedback']
        stage='verified' if metrics['success'] else 'parse/interface' if 'error' in feedback else 'compilation' if not feedback.get('compilation',{}).get('ok') else 'sealed' if record['development_passed'] else 'development'
        rows.append(dict(arm=arm,seed=spec['seed'],accepted=metrics['success'],stage=stage,dev=dev,sealed=sealed,
                         input_tokens=generation['prompt_tokens'],output_tokens=generation['generated_tokens']))
(out/'audit.json').write_text(json.dumps(rows,indent=2)+'\n')
