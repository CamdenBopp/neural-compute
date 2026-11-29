import json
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
parent=out.parent/'two-stage-1'
def read(p):return json.loads(p.read_text())
def save(p,data):
    with p.open('x') as f:json.dump(data,f,indent=2)
plan=read(parent/'plan.json')
backend=Path(read(out.parent/'pilot-1/plan.json')['backend'])
assert sha(backend)==plan['backend_sha'] and sha(MODEL)==plan['model_sha']
jobs={j['spec']['seed']:j for j in plan['jobs']}
cases=[]
for row in read(out.parent/'symbol-traces-1/audit.json'):
    if row['accepted']:continue
    trial=parent/row['arm']/str(row['seed'])
    prev=trial/'attempt-0'
    chat=read(prev/'messages.json')+[dict(role='assistant',content=read(prev/'generation.json')['text'])]
    base='The previous program failed development verification. Return one complete corrected C program for the original task. Check each symbol against its specified codeword, including length, bit order, timing and persistent state.'
    report='\nMeasured output from running the previous program once for each single-character input (decoded raw bits before lookup):\n'
    report+='\n'.join(c+' -> '+json.dumps(row['single'].get(c)) for c in 'ABCD')
    cases.append(dict(seed=row['seed'],parent_arm=row['arm'],program_sha=sha(prev/'program.wasm'),
                      chat=chat,control=base,feedback=base+report))
save(out/'plan.json',dict(cases=cases,arms=['control','feedback']))
model=CodeModel(str(MODEL))
experiment.extract=extract_final
experiment.verify=verify
results=[]
for arm in ('control','feedback'):
    for c in cases:
        j=jobs[c['seed']];s=j['spec']
        trial=out/arm/f"{c['parent_arm']}-{c['seed']}"
        chat=c['chat']+[dict(role='user',content=c[arm])]
        experiment.compile_program=lambda code,lang,t:compile_candidate(code,lang,t,s,backend.read_text())
        experiment.evaluation_messages=lambda *_:(j['dev'],j['sealed'])
        experiment.save(out/'status.json',dict(state='running',arm=arm,parent=c['parent_arm'],seed=c['seed'],completed=len(results)))
        r=experiment.trial(model,s,trial,c['seed'],attempts=1,temperature=0,starting_messages=chat,
                           parent_trial=parent/c['parent_arm']/str(c['seed']),generation_seed=98001,
                           evaluation_profile='registered-variable-visual',evaluation_policy_id='symbol-repair-'+arm,components=[dict(backend=sha(backend))])
        checks=[]
        attempt=trial/'attempt-0'
        for phase,key in [('development','dev'),('sealed','sealed')]:
            for i,msg in enumerate(j[key]):
                d=attempt/f'{phase}-{i}'
                if d.exists():
                    v=verify(d,s,msg,read(d/'result.json'))
                    assert v['passed']==read(d/'verification.json')['passed']
                    checks.append(v['passed'])
        assert r['success']==(len(checks)==6 and all(checks))
        extra=[]
        if r['success']:
            rng=np.random.default_rng([15491,c['seed']])
            for i,n in enumerate((5,8,12,17,j['bound'])):
                while True:
                    msg=''.join(rng.choice(list('ABCD'),n))
                    if msg not in j['dev']+j['sealed']:break
                d=trial/'fresh'/str(i)
                v=verify(d,s,msg,execute(attempt/'program.wasm',msg,d,seed=c['seed']))
                save(d/'verification.json',v)
                extra.append(v['passed'])
        results.append(dict(arm=arm,parent=c['parent_arm'],seed=c['seed'],passed=r['success'],checks=checks,extra=extra))
save(out/'results.json',results)
experiment.save(out/'status.json',dict(state='complete',completed=len(results)))
