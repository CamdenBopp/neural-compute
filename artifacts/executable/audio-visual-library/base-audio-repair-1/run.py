import json,re
from pathlib import Path
import numpy as np
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
parent=out.parent/'base-audio-acquisition-1'
def read(p):return json.loads(p.read_text())
def save(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2)
plan=read(parent/'plan.json')
backend=Path(plan['backend'])
assert sha(MODEL)==plan['model_sha'] and sha(backend)==plan['backend_sha']
parents=read(parent/'results.json');jobs=[]
for j,r in zip(plan['jobs'],parents,strict=True):
    if r['passed']:continue
    seed=j['spec']['seed']
    prior=parent/j['split']/str(seed)
    a=prior/'attempt-0'
    feedback=read(prior/'metrics.json')['attempts'][0]['feedback']
    observed=[]
    for f in sorted(a.glob('compile-*.stderr')):
        for line in f.read_text().splitlines():
            if 'error: ' in line:
                message=line.split('error: ',1)[1]
                if message not in observed:observed.append(message)
    if not observed and feedback.get('error'):observed.append(feedback['error'])
    if not observed:
        observed.extend(v['verification']['error'] for v in feedback.get('development',[]) if not v['verification']['passed'])
    if not observed:observed=['Development or subsequent acceptance failed. No further public diagnostic.']
    chat=read(a/'messages.json')+[dict(role='assistant',content=read(a/'generation.json')['text']),dict(role='user',content='The previous program failed verification. Observations:\n'+'\n'.join(observed[:3])+'\nReturn one corrected complete C program implementing the original request.')]
    jobs.append(j | dict(parent=str(prior),chat=chat))
save(out/'plan.json',dict(jobs=jobs,backend=str(backend),backend_sha=sha(backend),model_sha=sha(MODEL)))
model=CodeModel(str(MODEL));experiment.extract=extract_final;experiment.verify=verify
rows=[]
for j in jobs:
    s=j['spec'];seed=s['seed'];trial=out/j['split']/str(seed)
    experiment.save(out/'status.json',dict(state='running',seed=seed,completed=len(rows)))
    experiment.compile_program=lambda c,l,d:compile_candidate(c,l,d,s,backend.read_text())
    experiment.evaluation_messages=lambda *_:(j['dev'],j['sealed'])
    r=experiment.trial(model,s,trial,seed,attempts=1,temperature=0,starting_messages=j['chat'],generation_seed=98001,
                       evaluation_profile='registered-four-bit-audio',evaluation_policy_id='base-audio-feedback',parent_trial=j['parent'],components=[dict(backend=sha(backend),context_source=None)])
    extra=[]
    if r['success']:
        rng=np.random.default_rng([13242,seed])
        for i,n in enumerate([3,5,11,15,j['bound']]):
            while True:
                msg=''.join(rng.choice(list('ABCD'),n))
                if msg not in j['dev']+j['sealed']:break
            d=trial/'stress'/str(i)
            v=verify(d,s,msg,execute(trial/'attempt-0/program.wasm',msg,d,seed=seed))
            save(d/'verification.json',v);extra.append(v['passed'])
    rows.append(dict(seed=seed,split=j['split'],passed=r['success'],extra=extra))
save(out/'results.json',rows)
experiment.save(out/'status.json',dict(state='complete',completed=len(rows)))
