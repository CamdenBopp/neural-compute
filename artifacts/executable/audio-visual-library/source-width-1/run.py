import json
import re
from pathlib import Path
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
from executable.verifiers import visual_segments

out=Path(__file__).resolve().parent
parent=out.parent/'two-stage-1'
pilot=out.parent/'pilot-1'
def read(p):return json.loads(p.read_text())
def save(p,data):
    with p.open('x') as f:json.dump(data,f,indent=2)
plan=read(parent/'plan.json')
earlier=read(pilot/'plan.json')
audio=Path(earlier['sources']['related']['trial'])
old=read(audio/'spec.json')
source=(pilot/'related.c').read_text()
assert sha(pilot/'related.c')==plan['source_sha'] and sha(MODEL)==plan['model_sha']
backend=Path(earlier['backend'])
assert sha(backend)==plan['backend_sha']
sources={}
for width in (3,4,5):
    words={c:(w+'1')[:width] for c,w in old['codebook'].items()}
    assert len(set(words.values()))==4
    s=dict(old,codebook=words)
    body=source
    for c,word in words.items():
        start=body.index('            // "',body.index("if (c == '"+c+"')"))
        end=body.index('        } else',start)
        lines=['            // "'+word+'"']
        for i,b in enumerate(word):
            gap=s['symbol_gap_ms'] if i+1==len(word) else s['bit_gap_ms']
            lines.append(f"            cursor = nc_bit_pulse({b} ^ prev_encoded_bit, cursor, {s['bit_ms']}, {gap});")
            lines.append(f"            prev_encoded_bit = {b} ^ prev_encoded_bit;")
        body=body[:start]+'\n'.join(lines)+'\n'+body[end:]
    if width==4:assert body==source
    d=out/f'audio-{width}'
    assert compile_candidate(body,'c',d,s,(audio/'attempt-0/linked-function.c').read_text())['ok']
    save(d/'spec.json',s)
    for msg in ['A','B','C','D','ABCD','DCBAAB']:
        t=d/msg
        v=verify(t,s,msg,execute(d/'program.wasm',msg,t,seed=s['seed']))
        save(t/'verification.json',v)
        assert v['passed']
    sources[width]=body
save(out/'plan.json',dict(jobs=plan['jobs'],widths=[3,4,5],source_sha={k:sha(out/f'audio-{k}/candidate.c') for k in sources}))
model=CodeModel(str(MODEL))
experiment.extract=extract_final
experiment.verify=verify
rows=[]
for width,body in sources.items():
    for j in plan['jobs']:
        s=j['spec']; seed=s['seed']
        orig=parent/'direct'/str(seed)
        chat=read(orig/'attempt-0/messages.json')
        assert chat[1]['content'].count(source)==1 and chat[1]['content'].endswith(plan['source_suffix'])
        chat[1]['content']=chat[1]['content'].replace(source,body)
        experiment.save(out/'status.json',dict(state='running',width=width,seed=seed,completed=len(rows)))
        if width==4:
            trial=orig
            r=read(trial/'metrics.json')
            assert read(trial/'attempt-0/messages.json')==chat
        else:
            trial=out/f'visual-{width}'/str(seed)
            experiment.compile_program=lambda c,l,t:compile_candidate(c,l,t,s,backend.read_text())
            experiment.evaluation_messages=lambda *_:(j['dev'],j['sealed'])
            r=experiment.trial(model,s,trial,seed,attempts=1,temperature=0,starting_messages=chat,generation_seed=98001,
                        evaluation_profile='registered-variable-visual',evaluation_policy_id=f'source-width-{width}',
                        components=[dict(width=width,backend=sha(backend))])
        attempt=trial/'attempt-0'
        counts={}
        if r['attempts'][0]['feedback'].get('compilation',{}).get('ok'):
            for symbol in 'ABCD':
                d=out/'probes'/str(width)/str(seed)/symbol
                ex=execute(attempt/'program.wasm',symbol,d,seed=seed)
                if not ex['ok']:continue
                try:segments=visual_segments(d,s)
                except ValueError:continue
                counts[symbol]=sum(k in (0,1) for k,start,end in segments)
        rows.append(dict(width=width,seed=seed,expected={k:len(v) for k,v in s['codebook'].items()},counts=counts,
                         passed=r['success'],trial=str(trial)))
save(out/'results.json',rows)
experiment.save(out/'status.json',dict(state='complete',completed=len(rows)))
