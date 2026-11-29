"""Replay every available media verdict, verify actor identities, and report paired results."""
from pathlib import Path
import json
import sys
from collections import Counter
from executable.controller_transfer import sha,MODEL
from executable.topology_transfer import messages
from executable.topology_verifier import verify

study=Path(__file__).resolve().parent
out=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else study
actor=sys.argv[1]
def read(p):return json.loads(p.read_text())
plan=read(out/'plan.json')
assert actor in plan['actors'] and read(out/f'{actor}-status.json')['state']=='complete'
rows=read(out/actor/'results.json')
assert len(rows)==len({(r['context'],r['seed']) for r in rows})==16
assert sha(MODEL)==plan['model_sha']
adapter=None if actor=='base' else sha(out/'adapters'/actor/'adapters.safetensors')
src=study.parent/'pilot-1/related.c'
assert sha(src)==plan['source_sha']
summary={}
for r in rows:
    j=next(j for j in plan['jobs'] if j['spec']['seed']==r['seed'])
    s=j['spec'];context=r['context']
    d=out/actor/context/str(r['seed'])
    a=d/'attempt-0';chat=messages(s,j['kind'])
    if context=='source':
        chat[1]['content']+='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+src.read_text()+'\n```\n'
    assert read(a/'messages.json')==chat
    if actor!='base':assert read(out/'base'/context/str(r['seed'])/'attempt-0/messages.json')==chat
    assert read(d/'spec.json')==s
    manifest=read(d/'evaluation_manifest.json')
    assert manifest['development']==j['dev'] and manifest['sealed']==j['sealed']
    g=read(a/'generation.json')
    assert g['adapter_weights_sha256']==adapter and g['model_revision']==read(MODEL)['revision']
    assert g['seed']==98001 and g['temperature']==0 and g['max_tokens']==3600
    assert g['generated_token_ids']==list(map(int,(a/'response.partial.txt.token_ids.jsonl').read_text().splitlines()))
    checks=[];fuel=0
    for phase,key in [('development','dev'),('sealed','sealed')]:
        for i,msg in enumerate(j[key]):
            p=a/f'{phase}-{i}'
            if p.exists():
                execution=read(p/'result.json')
                v=verify(p,s,msg,execution)
                assert v['passed']==read(p/'verification.json')['passed']
                checks.append(v['passed']);fuel+=execution.get('fuel_used',0) or 0
    assert r['passed']==(len(checks)==6 and all(checks))
    fb=read(d/'metrics.json')['attempts'][0]['feedback']
    r.update(checks=checks,generated_tokens=g['generated_tokens'],fuel=fuel,
             wasm_bytes=(a/'program.wasm').stat().st_size if (a/'program.wasm').exists() else 0,
             stage='verified' if r['passed'] else 'interface' if 'error' in fb else 'compilation' if not fb.get('compilation',{}).get('ok') else 'media')
    counts=summary.setdefault(context+' '+j['kind'],Counter())
    counts.update(tasks=1,passed=int(r['passed']),generated_tokens=g['generated_tokens'],fuel=fuel)
(out/f'{actor}-audit.json').write_text(json.dumps(dict(actor=actor,adapter=adapter,summary=summary,rows=rows),indent=2)+'\n')
print(summary)
