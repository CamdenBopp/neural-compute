"""Paired audio-library transfer from a frozen model to new visual controllers."""
import hashlib
import json
from pathlib import Path
import sys

from executable import experiment
from executable.controller_transfer import MODEL
from executable.tasks import task
from executable.topology_transfer import acceptance, compile_candidate, messages, variants
from executable.topology_verifier import verify
from executable.prompts import extract_final

OUT=Path(__file__).resolve().parent
EXP=Path('artifacts/executable')
TOPO=EXP/'topology-transfer/pilot-1'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare():
    related=TOPO/'base/neutral-four-audio-31004'
    unrelated=EXP/'runs/20261124T130912427403Z/11-dtmf'
    sources={}
    for name,base in [('related',related),('unrelated',unrelated)]:
        metrics=read(base/'metrics.json')
        last=metrics['attempts'][-1]
        assert metrics['success'] and all(v['verification']['passed'] for v in last['sealed'])
        attempt=base/f"attempt-{last['attempt']}"
        if name=='related': source=(attempt/'candidate.c').read_text()
        else: source=extract_final(read(attempt/'generation.json')['text'])[1]
        path=OUT/f'{name}.c'
        path.write_text(source)
        sources[name]=dict(trial=str(base),metrics_sha256=sha(base/'metrics.json'),source_sha256=sha(path),bytes=path.stat().st_size)
    used=set()
    def words(spec):return tuple(spec['codebook'][c] for c in 'ABCD')
    for p in EXP.rglob('spec.json'):
        spec=read(p)
        if spec.get('kind')=='invented':used.add(words(spec))
    jobs=[]
    for seed in range(52000,53000):
        base=task('invented',seed,'visual')
        spec=variants(base)['neutral-four']
        if words(spec) in used or len({word.count('1')%2 for word in words(spec)})<2:continue
        dev,sealed,bound=acceptance(base,{'four':spec})
        jobs.append(dict(spec=spec,dev=dev,sealed=sealed,bound=bound))
        used.add(words(spec))
        if len(jobs)==4:break
    assert len(jobs)==4
    backend=TOPO/'visual-instrumented.c'
    plan=dict(jobs=jobs, sources=sources, model_sha256=sha(MODEL),backend=str(backend),backend_sha256=sha(backend),
              arms=['none','related','unrelated'],generation_seed=98001,
              scope='Selection and insertion of an entire verified audio program are supplied. Frozen base Qwen, no optimizer, no feedback. Related program is model-authored with supplied pulse backend; unrelated DTMF is a previously repaired, library-assisted audio program. Context lengths and APIs differ. Four paired four-bit visual codebooks excluded from observed spec files. One first greedy proposal per arm/task, independent visual decode on two development and four sealed messages. No learned retrieval or internalization claim.')
    with (OUT/'plan.json').open('x') as f:json.dump(plan,f,indent=2)
def run():
    from executable.model import CodeModel
    plan=read(OUT/'plan.json')
    assert sha(MODEL)==plan['model_sha256']
    backend=Path(plan['backend'])
    assert sha(backend)==plan['backend_sha256']
    model=CodeModel(str(MODEL))
    experiment.extract=extract_final
    experiment.verify=verify
    results=[]
    for arm in plan['arms']:
        for job in plan['jobs']:
            spec=job['spec']
            target=OUT/arm/str(spec['seed'])
            assert not target.exists()
            chat=messages(spec,'neutral-four')
            if arm!='none':
                p=OUT/f'{arm}.c'
                assert sha(p)==plan['sources'][arm]['source_sha256']
                chat[1]['content']+='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+p.read_text()+'\n```\n'
            experiment.compile_program=lambda c,l,t:compile_candidate(c,l,t,spec,backend.read_text())
            experiment.evaluation_messages=lambda *_:(job['dev'],job['sealed'])
            experiment.save(OUT/'status.json',dict(state='running',arm=arm,seed=spec['seed'],completed=len(results)))
            r=experiment.trial(model,spec,target,spec['seed'],attempts=1,temperature=0,starting_messages=chat,
                               generation_seed=plan['generation_seed'],evaluation_profile='registered-four-bit-visual',
                               evaluation_policy_id='fresh-'+arm+'-audio-source',components=[{'backend_sha256':plan['backend_sha256'],'context_source':plan['sources'].get(arm)}])
            results.append(dict(arm=arm,seed=spec['seed'],success=r['success']))
    experiment.save(OUT/'comparison.json',results)
    experiment.save(OUT/'status.json',dict(state='complete',completed=len(results)))
if __name__=='__main__':
    {'prepare':prepare,'run':run}[sys.argv[1]]()
