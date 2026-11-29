from pathlib import Path
import json
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.topology_transfer import messages,compile_candidate
from executable.topology_verifier import verify
from executable.runtime import execute
out=Path(__file__).resolve().parent
pilot=out.parent.parent/'pilot-1'
def read(p):return json.loads(p.read_text())
assert read(out.parent/'status.json')['state']=='complete'
plan=read(pilot/'plan.json')
assert sha(MODEL)==plan['model_sha256'] and sha(plan['backend'])==plan['backend_sha256']
audio=Path(plan['sources']['related']['trial'])
spec=read(audio/'spec.json')
backend=(audio/'attempt-0/linked-function.c').read_text()
source=(out/'template.c').read_text()
d=out/'audio-check'
assert compile_candidate(source,'c',d,spec,backend)['ok']
for phase,group in [('development','development'),('sealed','sealed')]:
    for i,msg in enumerate(read(audio/'evaluation_manifest.json')[group]):
        label=f'{phase}-{i}'
        p=d/label
        v=verify(p,spec,msg,execute(d/'program.wasm',msg,p,seed=spec['seed']))
        assert v['passed'] and sha(p/'audio.f32')==sha(audio/'attempt-0'/label/'audio.f32')
        experiment.save(p/'verification.json',v)
model=CodeModel(str(MODEL))
experiment.verify=verify
experiment.extract=extract_final
rows=[]
for job in read(out.parent/'plan.json')['jobs']:
    s=job['spec']
    chat=messages(s,'neutral-variable')
    chat[1]['content']+='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+source+'\n```\n'
    experiment.compile_program=lambda c,l,t:compile_candidate(c,l,t,s,Path(plan['backend']).read_text())
    experiment.evaluation_messages=lambda *_:(job['dev'],job['sealed'])
    trial=out/str(s['seed'])
    r=experiment.trial(model,s,trial,s['seed'],attempts=1,temperature=0,starting_messages=chat,generation_seed=98001,
                       evaluation_profile='registered-variable-visual',evaluation_policy_id='explicit-loop',components=[{'context':'experimenter-written','backend':plan['backend_sha256']}])
    checks=[]
    for phase,group in [('development','dev'),('sealed','sealed')]:
        for i,msg in enumerate(job[group]):
            p=trial/'attempt-0'/f'{phase}-{i}'
            if p.exists():checks.append(verify(p,s,msg,read(p/'result.json'))['passed'])
    assert r['success']==(len(checks)==6 and all(checks))
    rows.append(dict(seed=s['seed'],passed=r['success'],checks=checks))
experiment.save(out/'results.json',rows)
