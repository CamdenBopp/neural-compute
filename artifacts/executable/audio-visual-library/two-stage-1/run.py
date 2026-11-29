from pathlib import Path
import json
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.tasks import task
from executable.topology_transfer import messages,variants,acceptance,compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
lab=out.parent
def read(p):return json.loads(p.read_text())
def save(p,data):
    with p.open('x') as f: json.dump(data,f,indent=2)
def main():
    pilot=read(lab/'pilot-1/plan.json')
    backend=Path(pilot['backend'])
    src=lab/'pilot-1/related.c'
    assert sha(MODEL)==pilot['model_sha256'] and sha(src)==pilot['sources']['related']['source_sha256'] and sha(backend)==pilot['backend_sha256']
    used=set()
    def code(s):return tuple(s['codebook'][k] for k in 'ABCD')
    for p in Path('artifacts/executable').rglob('spec.json'):
        s=read(p)
        if s.get('kind')=='invented':used.add(code(s))
    for j in read(lab/'settings-1/plan.json')['jobs']:used.add(code(j['spec']))
    counts={True:0,False:0}
    jobs=[]
    for seed in range(92000,94000):
        base=task('invented',seed,'visual')
        s=variants(base)['neutral-variable']
        same=s['symbol_gap_ms']==83
        if counts[same]>=2 or code(s) in used or len({v.count('1')%2 for v in code(s)})<2:continue
        dev,sealed,bound=acceptance(base,{'variable':s})
        jobs.append(dict(spec=s,dev=dev,sealed=sealed,bound=bound))
        counts[same]+=1
        used.add(code(s))
        if len(jobs)==4:break
    assert len(jobs)==4
    system=read(lab/'settings-1/outline/request/62000/messages.json')[0]
    outline=read(lab/'settings-1/outline/plan.json')['suffix']
    source_suffix='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+src.read_text()+'\n```\n'
    prompts=[]
    for j in jobs:
        request=messages(j['spec'],'neutral-variable')[1]['content']
        first=request.index('Encode the runtime string')
        last=request.index('\nThe supplied backend',first)
        prompts.append(dict(extraction=[system,dict(role='user',content=request+outline)],restatement=request[first:last]))
    save(out/'plan.json',dict(jobs=jobs,prompts=prompts,source_suffix=source_suffix,arms=['direct','repeat','note'],model_sha=sha(MODEL),backend_sha=sha(backend),source_sha=sha(src)))
    model=CodeModel(str(MODEL))
    experiment.verify=verify
    experiment.extract=extract_final
    for j,p in zip(jobs,prompts):
        d=out/'extract'/str(j['spec']['seed'])
        d.mkdir(parents=True)
        g=model.generate(p['extraction'],seed=98001,max_tokens=256,temperature=0,stream_path=d/'response.txt')
        save(d/'generation.json',g)
    rows=[]
    for arm in ('direct','repeat','note'):
        for j,p in zip(jobs,prompts):
            s=j['spec']; seed=s['seed']
            chat=messages(s,'neutral-variable')
            chat[1]['content']+=source_suffix
            if arm!='direct':
                text=p['restatement'] if arm=='repeat' else read(out/'extract'/str(seed)/'generation.json')['text']
                chat[1]['content']+='\nCurrent task reminder:\n'+text+'\nReturn the complete C program.'
            experiment.compile_program=lambda c,l,t:compile_candidate(c,l,t,s,backend.read_text())
            experiment.evaluation_messages=lambda *_:(j['dev'],j['sealed'])
            experiment.save(out/'status.json',dict(state='running',completed=len(rows),arm=arm,seed=seed))
            r=experiment.trial(model,s,out/arm/str(seed),seed,attempts=1,temperature=0,starting_messages=chat,generation_seed=98001,
                    evaluation_profile='registered-variable-visual',evaluation_policy_id='two-stage-'+arm,components=[dict(source_sha=sha(src),backend_sha=sha(backend))])
            rows.append(dict(arm=arm,seed=seed,passed=r['success']))
    save(out/'comparison.json',rows)
    experiment.save(out/'status.json',dict(state='complete',completed=len(rows)))
if __name__=='__main__':main()
