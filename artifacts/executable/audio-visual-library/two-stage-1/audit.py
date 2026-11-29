from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np
from executable.runtime import execute
from executable.topology_transfer import messages
from executable.topology_verifier import verify
from executable.controller_transfer import MODEL
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/'settings-1'))
from run import parse
def read(p):return json.loads(p.read_text())
plan=read(out/'plan.json')
rows=read(out/'comparison.json')
assert len(rows)==len({(r['arm'],r['seed']) for r in rows})==12
counts=Counter()
notes=[]
for j,p in zip(plan['jobs'],plan['prompts'],strict=True):
    s=j['spec']; seed=s['seed']
    base=out/'extract'/str(seed)
    g=read(base/'generation.json')
    try: settings=parse(g['text'])
    except (TypeError,ValueError): settings=None
    expected=dict(words=s['codebook'],signal_ms=s['bit_ms'],bit_gap_ms=s['bit_gap_ms'],symbol_gap_ms=s['symbol_gap_ms'])
    assert g['generated_token_ids']==list(map(int,(base/'response.txt.token_ids.jsonl').read_text().splitlines()))
    notes.append(dict(seed=seed,exact=settings==expected,extraction_tokens=g['generated_tokens']))
    for arm in plan['arms']:
        r=next(r for r in rows if r['seed']==seed and r['arm']==arm)
        trial=out/arm/str(seed)
        d=trial/'attempt-0'
        chat=messages(s,'neutral-variable')
        chat[1]['content']+=plan['source_suffix']
        if arm!='direct':
            reminder=p['restatement'] if arm=='repeat' else g['text']
            chat[1]['content']+='\nCurrent task reminder:\n'+reminder+'\nReturn the complete C program.'
        assert read(d/'messages.json')==chat
        cg=read(d/'generation.json')
        assert cg['generated_token_ids']==list(map(int,(d/'response.partial.txt.token_ids.jsonl').read_text().splitlines()))
        assert cg['adapter'] is None and cg['seed']==98001 and cg['temperature']==0 and cg['max_tokens']==3600
        assert cg['model_revision']==g['model_revision']==read(MODEL)['revision']
        assert read(trial/'spec.json')==s
        manifest=read(trial/'evaluation_manifest.json')
        assert manifest['development']==j['dev'] and manifest['sealed']==j['sealed']
        checks=[]
        for phase,key in [('development','dev'),('sealed','sealed')]:
            for i,msg in enumerate(j[key]):
                path=d/f'{phase}-{i}'
                if path.exists():
                    v=verify(path,s,msg,read(path/'result.json'))
                    assert v['passed']==read(path/'verification.json')['passed']
                    checks.append(v['passed'])
        assert r['passed']==(len(checks)==6 and all(checks))
        counts[arm]+=r['passed']
        feedback=read(trial/'metrics.json')['attempts'][0]['feedback']
        r.update(checks=checks,tokens=cg['generated_tokens'],exact_note=settings==expected,
                 stage='verified' if r['passed'] else 'parse/interface' if 'error' in feedback else 'compilation' if not feedback.get('compilation',{}).get('ok') else 'media',
                 extra_checks=[])
        if r['passed']:
            rng=np.random.default_rng([97301,seed])
            for i,n in enumerate((3,7,13,j['bound'])):
                while True:
                    msg=''.join(rng.choice(list('ABCD'),n))
                    if msg not in j['dev']+j['sealed']:break
                path=out/'stress'/arm/str(seed)/str(i)
                verdict=verify(path,s,msg,execute(d/'program.wasm',msg,path,seed=seed))
                (path/'verification.json').write_text(json.dumps(verdict)+'\n')
                r['extra_checks'].append(verdict['passed'])
(out/'audit.json').write_text(json.dumps(dict(notes=notes,counts=counts,rows=rows),indent=2)+'\n')
print(counts)
