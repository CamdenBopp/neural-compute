"""Live two-stage library lookup and generation on new variable-width targets."""
import json
from pathlib import Path
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.tasks import task
from executable.topology_transfer import acceptance,compile_candidate,messages,variants
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
pilot=out.parent/'pilot-1'
selector=out.parent/'selection-1'
def read(p):return json.loads(p.read_text())
def save(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2)
original=read(pilot/'plan.json')
prototypes=read(selector/'plan.json')[:2]
used=set()
for p in Path('artifacts/executable').rglob('spec.json'):
    data=read(p)
    if data.get('kind')=='invented':used.add(tuple(data['codebook'][x] for x in 'ABCD'))
jobs=[]
for seed in range(62000,63000):
    base=task('invented',seed,'visual')
    s=variants(base)['neutral-variable']
    key=tuple(s['codebook'][x] for x in 'ABCD')
    if key in used or len({w.count('1')%2 for w in key})<2:continue
    dev,sealed,bound=acceptance(base,{'variable':s})
    jobs.append(dict(spec=s,dev=dev,sealed=sealed,bound=bound))
    used.add(key)
    if len(jobs)==2:break
assert len(jobs)==2
save(out/'plan.json',dict(jobs=jobs,arms=['none','selected','unrelated'],scope='Two fresh variable-length visual codebooks, all three arms on each. Baseline first; frozen model selects among the unchanged two behavior-only descriptions or NONE. Alternate catalog order across tasks. Invalid/abstain supplies no source. Fresh independent chat for generation, one greedy candidate, no repair. Fixed unrelated-source comparison. Retain all intermediate choices and outcomes. Selected source is from a fixed-width audio task.'))
assert sha(MODEL)==original['model_sha256']
backend=Path(original['backend'])
assert sha(backend)==original['backend_sha256']
for name,entry in original['sources'].items():
    assert sha(pilot/f'{name}.c')==entry['source_sha256']
model=CodeModel(str(MODEL))
experiment.verify=verify
experiment.extract=extract_final
rows=[]
for arm in ('none','selected','unrelated'):
    for i,j in enumerate(jobs):
        spec=j['spec']
        chat=messages(spec,'neutral-variable')
        selected=arm
        if arm=='selected':
            template=prototypes[i]
            original_user=template['chat'][1]['content']
            catalog=original_user[original_user.rindex('\n\nAvailable routines:'):]
            lookup=[template['chat'][0],dict(role='user',content='Current task:\n'+chat[1]['content']+catalog)]
            d=out/f"lookup-{spec['seed']}"
            d.mkdir()
            save(d/'messages.json',lookup)
            g=model.generate(lookup,seed=98001,max_tokens=8,temperature=0,stream_path=d/'response.txt')
            save(d/'generation.json',g)
            selected=dict(zip('AB',template['names'])).get(g['text'].strip(),'none')
        if selected!='none':
            chat[1]['content']+='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+(pilot/f'{selected}.c').read_text()+'\n```\n'
        experiment.compile_program=lambda c,l,t:compile_candidate(c,l,t,spec,backend.read_text())
        experiment.evaluation_messages=lambda *_:(j['dev'],j['sealed'])
        experiment.save(out/'status.json',dict(state='running',arm=arm,seed=spec['seed'],completed=len(rows)))
        r=experiment.trial(model,spec,out/arm/str(spec['seed']),spec['seed'],attempts=1,temperature=0,
                           starting_messages=chat,generation_seed=98001,evaluation_profile='registered-variable-visual',
                           evaluation_policy_id='variable-'+arm,components=[{'backend_sha256':original['backend_sha256'],'context':selected}])
        rows.append(dict(arm=arm,source=selected,seed=spec['seed'],passed=r['success']))
save(out/'comparison.json',rows)
experiment.save(out/'status.json',dict(state='complete',completed=len(rows)))
