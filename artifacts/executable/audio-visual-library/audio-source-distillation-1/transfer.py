"""Isolate the example-assisted corpus and its checkpoints from the primary experiment."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from executable.controller_transfer import sha
from executable.prompts import extract_final
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
lab=out.parent
transfer=out/'weight-transfer'
primary=lab/'weight-transfer-1'
def read(p):return json.loads(p.read_text())
def save(p,v):
    with p.open('x') as f:json.dump(v,f,indent=2)
def update(**v):(transfer/'status.json').write_text(json.dumps(v,indent=2)+'\n')
def lines(p,rows):p.write_text(''.join(json.dumps(r)+'\n' for r in rows))
def prepare():
    transfer.mkdir()
    plan=read(primary/'plan.json')
    save(transfer/'plan.json',plan)
    (transfer/'base').symlink_to((primary/'base').resolve(),target_is_directory=True)
    origins=read(lab/'base-audio-acquisition-1/plan.json')['jobs']
    recorded=read(out/'plan.json')
    rows=read(out/'results.json')
    data={'train':[],'valid':[]};inventory=[];trajectories=[];used=set();details=[]
    visual={tuple(j['spec']['codebook'][c] for c in 'ABCD') for j in plan['jobs']}
    for j,old,r in zip(recorded['jobs'],origins,rows,strict=True):
        s=j['spec'];seed=s['seed'];part=j['split']
        d=out/part/str(seed); a=d/'attempt-0'
        g=read(a/'generation.json')
        assert seed==r['seed'] and r['split']==part and s==old['spec'] and old['split']==part
        assert old['chat'][0]==j['chat'][0] and j['chat'][1]['content']==old['chat'][1]['content']+recorded['cue']
        assert read(a/'messages.json')==j['chat'] and s['modality']=='audio'
        assert tuple(s['codebook'][k] for k in 'ABCD') not in visual
        assert g['adapter'] is None and g['seed']==98001 and g['temperature']==0
        assert g['generated_token_ids']==list(map(int,(a/'response.partial.txt.token_ids.jsonl').read_text().splitlines()))
        checks=[]
        for phase,key in [('development','dev'),('sealed','sealed')]:
            for i,msg in enumerate(j[key]):
                p=a/f'{phase}-{i}'
                if p.exists():
                    v=verify(p,s,msg,read(p/'result.json'))
                    assert v['passed']==read(p/'verification.json')['passed']
                    checks.append(v['passed'])
        assert r['passed']==(len(checks)==6 and all(checks))
        for i,passed in enumerate(r['extra']):
            p=d/'stress'/str(i);v=read(p/'verification.json')
            assert v['expected'] not in j['dev']+j['sealed'] and verify(p,s,v['expected'],read(p/'result.json'))['passed']==passed
        qualify=r['passed'] and len(r['extra'])==5 and all(r['extra'])
        details.append(dict(seed=seed,part=part,passed=r['passed'],qualified=qualify,checks=checks,extra=r['extra']))
        if not qualify:continue
        src=a/'candidate.c'; identity=sha(src)
        assert extract_final(g['text'])[1]==src.read_text()
        if identity in used:continue
        used.add(identity)
        data[part].append(dict(messages=old['chat']+[dict(role='assistant',content='```c\n'+src.read_text().rstrip()+'\n```')]))
        inventory.append(dict(split=part,kind='invented',modality='audio',task_seed=seed,source=str(a),source_sha256=identity,source_origin='frozen-base-verified-audio-source-distillation',target_type='controller',on_policy_rl_eligible=False,components=[dict(backend=recorded['backend_sha'],context_source=recorded['acquisition_reference_sha256'])]))
        trajectories.append(dict(seed=seed,split=part,acquisition=str(a),generation_sha=sha(a/'generation.json'),cue=recorded['cue']))
    counts={part:len(rows) for part,rows in data.items()}
    save(out/'audit.json',dict(qualified=counts,details=details))
    if counts['train']<2 or counts['valid']<1:
        update(state='insufficient-qualified-audio',**counts);return False
    d=transfer/'corpus';d.mkdir()
    for part,rows in data.items():lines(d/f'{part}.jsonl',rows)
    lines(d/'trajectories.jsonl',trajectories)
    save(d/'manifest.json',dict(**counts,trajectories=len(trajectories),inventory=inventory,validation_seeds=[r['task_seed'] for r in inventory if r['split']=='valid'],file_sha256={p.name:sha(p) for p in d.iterdir()},policy='Full verified audio-source-assisted distillation of audio-only controller C into source-free prompts. No native substitutions, visual targets, library publications or RL credit.'))
    return True
def run(actor):
    spec=importlib.util.spec_from_file_location('frozen_weight_evaluator',primary/'experiment.py')
    runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
    runner.out=transfer
    runner.run(actor)
if __name__=='__main__':
    if len(sys.argv)>1:run(sys.argv[1])
    elif prepare():
        python=str(Path.cwd()/'.venv-executable/bin/python')
        for seed in (7101,7102):
            actor=f'audio-{seed}'
            for label,args in [(f'train-{seed}',['-m','executable.train','--data',transfer/'corpus','--model-manifest','artifacts/executable/model-qwen3-4b-upstream-template.json','--output',transfer/'adapters'/actor,'--iters','40','--seed',str(seed),'--loss-policy','assistant']),
                               (f'evaluate-{seed}',[Path(__file__),actor])]:
                update(state='running',step=label)
                with (transfer/f'{label}.log').open('xb') as f:
                    result=subprocess.run([python,'-B',*map(str,args)],stdout=f,stderr=subprocess.STDOUT)
                if result.returncode:
                    update(state='stopped-for-inspection',step=label,returncode=result.returncode);sys.exit(result.returncode)
        update(state='evaluation-complete')
