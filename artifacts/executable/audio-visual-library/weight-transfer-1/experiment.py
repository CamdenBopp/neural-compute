from pathlib import Path
import json
import sys
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.tasks import task
from executable.topology_transfer import messages,variants,acceptance,compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
pilot=out.parent/'pilot-1'
def read(p):return json.loads(p.read_text())
def save(p,data):
    with p.open('x') as f:json.dump(data,f,indent=2)
def code(s):return tuple(s['codebook'][k] for k in 'ABCD')
def prepare():
    old=read(pilot/'plan.json')
    used=set()
    for path in Path('artifacts/executable').rglob('spec.json'):
        s=read(path)
        if s.get('kind')=='invented':used.add(code(s))
    for folder in ('base-audio-acquisition-1','settings-1','two-stage-1'):
        for j in read(out.parent/folder/'plan.json')['jobs']:used.add(code(j['spec']))
    jobs=[]
    for kind in ('neutral-four','neutral-variable'):
        counts={True:0,False:0}
        for seed in range(112000 if kind=='neutral-four' else 113000,114000):
            base=task('invented',seed,'visual')
            s=variants(base)[kind]
            same=s['symbol_gap_ms']==83
            if counts[same]>=2 or code(s) in used or len({v.count('1')%2 for v in code(s)})<2:continue
            dev,sealed,bound=acceptance(base,{kind:s})
            jobs.append(dict(kind=kind,spec=s,dev=dev,sealed=sealed,bound=bound))
            used.add(code(s)); counts[same]+=1
            if sum(counts.values())==4:break
    assert len(jobs)==len({j['spec']['seed'] for j in jobs})==8
    save(out/'plan.json',dict(jobs=jobs,model_sha=old['model_sha256'],backend=old['backend'],backend_sha=old['backend_sha256'],
                               source_sha=old['sources']['related']['source_sha256'],actors=['base','audio-7101','audio-7102']))
def run(actor):
    plan=read(out/'plan.json')
    assert actor in plan['actors']
    backend=Path(plan['backend'])
    assert sha(MODEL)==plan['model_sha'] and sha(pilot/'related.c')==plan['source_sha'] and sha(backend)==plan['backend_sha']
    adapter=None if actor=='base' else out/'adapters'/actor
    if adapter:
        assert read(out/'base/results.json') and read(adapter/'status.json')['returncode']==0
    model=CodeModel(str(MODEL),str(adapter) if adapter else None)
    experiment.verify=verify
    experiment.extract=extract_final
    rows=[]
    for context in ('none','source'):
        for j in plan['jobs']:
            s=j['spec'];seed=s['seed']
            trial=out/actor/context/str(seed)
            assert not trial.exists()
            chat=messages(s,j['kind'])
            if context=='source':
                chat[1]['content']+='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+(pilot/'related.c').read_text()+'\n```\n'
            experiment.save(out/f'{actor}-status.json',dict(state='running',context=context,seed=seed,completed=len(rows)))
            experiment.compile_program=lambda c,l,d:compile_candidate(c,l,d,s,backend.read_text())
            experiment.evaluation_messages=lambda *_:(j['dev'],j['sealed'])
            r=experiment.trial(model,s,trial,seed,attempts=1,temperature=0,starting_messages=chat,generation_seed=98001,
               evaluation_profile='reserved-weight-transfer',evaluation_policy_id='weight-transfer-'+context,components=[dict(backend=sha(backend),source=plan['source_sha'] if context=='source' else None)])
            rows.append(dict(context=context,kind=j['kind'],seed=seed,passed=r['success']))
    save(out/actor/'results.json',rows)
    experiment.save(out/f'{actor}-status.json',dict(state='complete',completed=len(rows)))
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    else:run(sys.argv[1])
