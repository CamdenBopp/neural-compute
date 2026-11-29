import json
import sys
from pathlib import Path
import numpy as np
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.runtime import execute
from executable.tasks import task
from executable.topology_transfer import variants,messages,acceptance,compile_candidate
from executable.topology_verifier import verify
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def save(p,data):
    with p.open('x') as f:json.dump(data,f,indent=2)
def prepare():
    root=Path('artifacts/executable')
    used=set()
    for p in root.rglob('spec.json'):
        s=read(p)
        if s.get('kind')=='invented':used.add(tuple(s['codebook'][k] for k in 'ABCD'))
    jobs=[]
    for seed in range(102000,104000):
        base=task('invented',seed,'audio')
        s=variants(base)['neutral-four']
        key=tuple(s['codebook'][k] for k in 'ABCD')
        if key in used or len({x.count('1')%2 for x in key})<2:continue
        dev,sealed,bound=acceptance(base,{'four':s})
        chat=messages(s,'neutral-four')
        req=chat[1]['content']
        start=req.index('Encode the runtime string')
        end=req.index('\nThe supplied backend',start)
        chat[1]['content']+='\nCurrent task reminder:\n'+req[start:end]+'\nReturn the complete C program.'
        jobs.append(dict(spec=s,dev=dev,sealed=sealed,bound=bound,chat=chat,split='train' if len(jobs)<8 else 'valid'))
        used.add(key)
        if len(jobs)==12:break
    assert len(jobs)==12
    backend=root/'topology-transfer/pilot-1/audio-instrumented.c'
    save(out/'plan.json',dict(jobs=jobs,model_sha=sha(MODEL),backend=str(backend),backend_sha=sha(backend)))
def run():
    plan=read(out/'plan.json')
    backend=Path(plan['backend'])
    assert sha(backend)==plan['backend_sha'] and sha(MODEL)==plan['model_sha']
    model=CodeModel(str(MODEL))
    experiment.extract=extract_final
    experiment.verify=verify
    rows=[]
    for j in plan['jobs']:
        s=j['spec'];seed=s['seed']
        trial=out/j['split']/str(seed)
        assert not trial.exists()
        experiment.save(out/'status.json',dict(state='running',seed=seed,completed=len(rows)))
        experiment.compile_program=lambda code,l,d:compile_candidate(code,l,d,s,backend.read_text())
        experiment.evaluation_messages=lambda *_:(j['dev'],j['sealed'])
        r=experiment.trial(model,s,trial,seed,attempts=1,temperature=0,starting_messages=j['chat'],generation_seed=98001,
                           evaluation_profile='registered-four-bit-audio',evaluation_policy_id='base-audio-acquisition',components=[dict(backend=sha(backend),context_source=None)])
        extra=[]
        if r['success']:
            rng=np.random.default_rng([13242,seed])
            for i,n in enumerate([3,5,11,15,j['bound']]):
                while True:
                    msg=''.join(rng.choice(list('ABCD'),n))
                    if msg not in j['dev']+j['sealed']:break
                d=trial/'stress'/str(i)
                v=verify(d,s,msg,execute(trial/'attempt-0/program.wasm',msg,d,seed=seed))
                save(d/'verification.json',v)
                extra.append(v['passed'])
        rows.append(dict(seed=seed,split=j['split'],passed=r['success'],extra=extra))
    save(out/'results.json',rows)
    experiment.save(out/'status.json',dict(state='complete',completed=len(rows)))
if __name__=='__main__':{'prepare':prepare,'run':run}[sys.argv[1]]()
