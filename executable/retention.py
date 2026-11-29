"""Prospective matched retention audit; no weight updates or hidden repairs."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tarfile
import shutil

ROOT=Path('artifacts/executable/retention/pilot-1')
MODEL=Path('artifacts/executable/model-qwen3-4b-upstream-template.json')
ADAPTER=Path('artifacts/executable/repair-distillation/template-control-1/adapter')
REFERENCE=Path('artifacts/executable/library/6a200bdf27d483d4bb2e7fac6536c947e005fae1380741454278986acd09a60d/program.c')
FAMILIES=['echo','oscillator','dtmf','dtmf-reference','morse','invented-text']
SNAPSHOT_DOC='input_read is a non-consuming snapshot, not a stream: every call copies the same entire message and returns the same byte length. It does not advance a cursor or eventually reach EOF. Read the message once per run. Capacity must fit the complete message.'


def clean_storage_pause(root):
    """Validate a pause before an unstarted request, never an incomplete action."""
    root=Path(root);plan=json.loads((root/'plan.json').read_text())
    marker=json.loads((root/'storage-pause.json').read_text())
    if hashlib.sha256((root/'plan.json').read_bytes()).hexdigest()!=marker['plan_sha256']:
        raise ValueError('Storage pause scientific plan changed')
    names=[job['name'] for job in plan['jobs']];completed=[]
    for job in plan['jobs']:
        target=root/'adapted'/job['name'];metrics=target/'metrics.json'
        if metrics.exists():
            value=json.loads(metrics.read_text())
            if len(value['attempts'])!=1 or value['generation_seed']!=job['generation_seed']:
                raise ValueError('Completed action differs from registered one-candidate budget')
            if any(text in json.dumps(value).lower() for text in ['no space left on device','errno 28','input/output error']):
                raise ValueError('Completed outcome contains an infrastructure error; inspect without resampling')
            completed.append(job['name'])
        elif target.exists():raise ValueError('Partial action is not a clean storage boundary')
    if completed!=names[:len(completed)] or completed!=marker['completed']:
        raise ValueError('Storage pause does not match the completed request prefix')
    if len(completed)>=len(names) or names[len(completed)]!=marker['next']:
        raise ValueError('Storage pause next request differs from registration')
    return marker


def save(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n')


def archive_incomplete_generation(target,job_name,seed,reason):
    target=Path(target)
    if not reason:raise ValueError('Explicit infrastructure reason required')
    if any(target.rglob('generation.json')) or any(target.rglob('compilation.json')):
        raise ValueError('Cannot regenerate an already completed or evaluated proposal')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');archive=target.parent/'interrupted'/(job_name+'-'+stamp)
    archive.parent.mkdir(exist_ok=True)
    inventory={str(p.relative_to(target)):hashlib.sha256(p.read_bytes()).hexdigest() for p in target.rglob('*') if p.is_file()}
    target.rename(archive)
    assert all(hashlib.sha256((archive/name).read_bytes()).hexdigest()==sha for name,sha in inventory.items())
    receipt=target.parent/('resume-'+stamp+'.json')
    save(receipt,{'job':job_name,'archive':str(archive),'reason':reason,'generation_seed':seed,'preserved_files':inventory,
                 'scope':'Incomplete generation only; no program was evaluated. Restart same registered prompt and seed. Completed trials skipped.'})
    return receipt


def prepare(root=ROOT):
    from executable.tasks import task
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    text_seeds=[]
    for seed in range(15000,16000):
        spec=task('invented',seed,'text')
        if len({sum(map(int,word))%2 for word in spec['codebook'].values()})==2:text_seeds.append(seed)
        if len(text_seeds)==3:break
    jobs=[]
    for family in FAMILIES:
        for index in range(3):
            seed=text_seeds[index] if family=='invented-text' else 15000+index
            if family in ['echo','oscillator']:
                spec={'kind':family,'modality':'text' if family=='echo' else 'audio','seed':seed,'sample_rate':8000}
            else:spec=task('invented',seed,'text') if family=='invented-text' else task('dtmf' if family=='dtmf-reference' else family,seed)
            jobs.append({'name':f'{family}-{index}','family':family,'spec':spec,'generation_seed':95001+index,
                         'profile':'bounded-lengths' if family=='invented-text' else 'short','reference':family=='dtmf-reference'})
    status=json.loads((ADAPTER/'status.json').read_text());assert status['returncode']==0
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'model_manifest':str(MODEL),'adapter':str(ADAPTER),
          'adapter_sha256':hashlib.sha256((ADAPTER/'adapters.safetensors').read_bytes()).hexdigest(),
          'reference':str(REFERENCE),'reference_sha256':hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
          'jobs':jobs,'arms':['base','adapted'],'sampling':{'temperature':.7,'top_p':.8,'top_k':20,'attempts':1},
          'scope':'Exploratory matched retention/generalization audit after visual-only adaptation. Three sampled proposals per family, not three independent task definitions for fixed standard tasks. No inference-time repair, linked primitives or new training. Equal explicit source reference only in the DTMF-reference condition.',
          'interpretation':'Base-success/adapted-failure pairs flag possible interference; three stochastic proposals cannot establish a population forgetting rate. A skill absent from the base in this audit cannot be classified as forgotten. Original historical scores remain separate.',
          'compiler':'standard-c-sdk-v2','code_extraction':'final complete block','sealed_policy':'Two development messages and four sealed; one candidate, no feedback to another proposal.'}
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(root,flush=True)


def run(root,arm,resume=False,resume_reason=None,storage_guard=False):
    from executable import experiment, bootstrap, contracts, tasks, verifiers
    from executable.compiler_sdk import compile_program_v2
    from executable.model import CodeModel
    from executable.prompts import extract_final
    root=Path(root);plan=json.loads((root/'plan.json').read_text())
    if storage_guard and arm!='adapted':raise ValueError('Clean storage guard is restricted to the registered adapted retention arm')
    adapter=Path(plan['adapter']);reference=Path(plan['reference'])
    assert hashlib.sha256((adapter/'adapters.safetensors').read_bytes()).hexdigest()==plan['adapter_sha256']
    assert hashlib.sha256(reference.read_bytes()).hexdigest()==plan['reference_sha256']
    if resume and not resume_reason:raise ValueError('Explicit infrastructure reason required to resume')
    directory=root/arm
    if resume and not directory.exists():raise ValueError('Resume requires an existing arm')
    directory.mkdir(exist_ok=resume)
    if storage_guard and resume:
        clean_storage_pause(root)
        archive=root/'storage-pauses';archive.mkdir(exist_ok=True)
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        (root/'storage-pause.json').rename(archive/(stamp+'.json'))
    experiment.compile_program=compile_program_v2;experiment.extract=extract_final
    model=CodeModel(plan['model_manifest'],str(adapter) if arm=='adapted' else None,top_p=.8,top_k=20)
    if arm=='adapted':assert model.adapter_weights_sha256==plan['adapter_sha256']
    results=[]
    for job in plan['jobs']:
        target=directory/job['name'];metrics=target/'metrics.json'
        if resume and metrics.exists():
            completed=json.loads(metrics.read_text())
            if len(completed['attempts'])!=1 or completed['generation_seed']!=job['generation_seed']:
                raise ValueError('Completed job does not match registered budget/seed')
            results.append({'name':job['name'],'family':job['family'],'success':completed['success']});continue
        if resume and target.exists():
            archive_incomplete_generation(target,job['name'],job['generation_seed'],resume_reason)
        if storage_guard and shutil.disk_usage(root).free<192*1024**2:
            save(root/'storage-pause.json',{'next':job['name'],'completed':[row['name'] for row in results],
                 'plan_sha256':hashlib.sha256((root/'plan.json').read_bytes()).hexdigest(),
                 'scope':'Before creating or sampling the next request. Completed actions preserved; no partial action may auto-resume.'})
            raise RuntimeError('Clean storage pause before unstarted retention request: '+job['name'])
        auxiliary=job['family'] in ['echo','oscillator']
        initial=bootstrap.initial if auxiliary else contracts.initial
        if plan.get('input_snapshot_docs'):
            if job['family']!='echo':raise ValueError('Snapshot-contract diagnostic is restricted to echo')
            def clarified(spec,library=None,fn=initial):
                chat=fn(spec,library)
                if SNAPSHOT_DOC not in chat[1]['content']:chat[1]['content']+='\n'+SNAPSHOT_DOC
                return chat
            experiment.initial=clarified
        else:experiment.initial=initial
        if job.get('frozen_prompt'):
            payload=Path(job['frozen_prompt']).read_bytes()
            if hashlib.sha256(payload).hexdigest()!=job['frozen_prompt_sha256']:raise ValueError('Frozen prompt differs from registration')
            frozen=json.loads(payload)
            if [message['role'] for message in frozen]!=['system','user']:raise ValueError('Frozen prompt must contain only the initial request')
            experiment.initial=lambda spec,library=None,chat=frozen:json.loads(json.dumps(chat))
        if arm=='adapted':
            baseline=root/'base'/job['name']
            if not (baseline/'metrics.json').exists():raise ValueError('Finish frozen baseline before adapted evaluation')
            if json.loads((baseline/'spec.json').read_text())!=job['spec']:raise ValueError('Baseline specification differs from registered job')
            frozen=json.loads((baseline/'attempt-0/messages.json').read_text())
            if [message['role'] for message in frozen]!=['system','user']:raise ValueError('Only the initial baseline request may be reused')
            experiment.initial=lambda spec,library=None,chat=frozen:json.loads(json.dumps(chat))
        experiment.evaluation_messages=bootstrap.evaluation_messages if auxiliary else tasks.evaluation_messages
        experiment.verify=bootstrap.verify if auxiliary else verifiers.verify
        result=experiment.trial(model,job['spec'],target,job['spec']['seed'],attempts=1,
                                library=reference.read_text() if job['reference'] else None,
                                temperature=.7,generation_seed=job['generation_seed'],evaluation_profile=job['profile'])
        if job.get('frozen_prompt_ids_sha256'):
            generated=json.loads((target/'attempt-0/generation.json').read_text())
            actual=hashlib.sha256(json.dumps(generated['prompt_token_ids']).encode()).hexdigest()
            if actual!=job['frozen_prompt_ids_sha256']:raise ValueError('Actual token prefix differs from the frozen registered request')
        results.append({'name':job['name'],'family':job['family'],'success':result['success']})
        save(directory/'summary.json',{'completed':len(results),'expected':len(plan['jobs']),'results':results})
    library_root = plan.get('library_root', 'artifacts/executable/library')
    save(directory/'retained.json',[experiment.retain(directory/job['name'],library_root) for job in plan['jobs']])
    print(json.dumps({'arm':arm,'completed':len(results),'success':sum(r['success'] for r in results)}),flush=True)


def summarize(root):
    from executable.report import summarize as report
    root=Path(root);plan=json.loads((root/'plan.json').read_text());by_arm={}
    for arm in plan['arms']:
        records={}
        if (root/arm).exists():
            analysis=report(root/arm);save(root/arm/'analysis.json',analysis)
            records={row['task']:row for row in analysis['trials']}
        by_arm[arm]=records
    rows=[];prompt_checks=[]
    for job in plan['jobs']:
        if not all(job['name'] in by_arm[arm] for arm in plan['arms']):continue
        directories=[root/arm/job['name'] for arm in plan['arms']]
        messages=[json.loads((directory/'attempt-0/messages.json').read_text()) for directory in directories]
        generations=[json.loads((directory/'attempt-0/generation.json').read_text()) for directory in directories]
        manifests=[json.loads((directory/'evaluation_manifest.json').read_text()) for directory in directories]
        if messages[0]!=messages[1] or generations[0]['prompt_token_ids']!=generations[1]['prompt_token_ids'] or manifests[0]!=manifests[1]:
            raise ValueError('Retention pair differs in prompt or evaluation messages: '+job['name'])
        if any(generations[0][key]!=generations[1][key] for key in ['seed','temperature','top_p','top_k','model_revision','chat_template_sha256']):
            raise ValueError('Retention pair differs in sampler or base model identity: '+job['name'])
        prompt_checks.append({'job':job['name'],'identical_messages':True,'identical_prompt_token_ids':True,'identical_evaluation_manifest':True,'matched_sampler':True})
    for family in dict.fromkeys(job['family'] for job in plan['jobs']):
        jobs=[job for job in plan['jobs'] if job['family']==family]
        matched=[job for job in jobs if all(job['name'] in by_arm[arm] for arm in plan['arms'])]
        rows.append({'family':family,'expected':len(jobs),
                     'arms':{arm:{'completed':sum(job['name'] in by_arm[arm] for job in jobs),
                                  'success':sum(by_arm[arm].get(job['name'],{}).get('success',False) for job in jobs)} for arm in plan['arms']},
                     'matched':len(matched),'base_only_success':sum(by_arm['base'][job['name']]['success'] and not by_arm['adapted'][job['name']]['success'] for job in matched),
                     'adapted_only_success':sum(by_arm['adapted'][job['name']]['success'] and not by_arm['base'][job['name']]['success'] for job in matched)})
    result={'complete':all(len(by_arm[arm])==len(plan['jobs']) for arm in plan['arms']),'rows':rows,'paired_input_checks':prompt_checks,'scope':plan['scope'],'interpretation':plan['interpretation']}
    save(root/'comparison.json',result);print(json.dumps(result,indent=2))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','base','adapted','summarize']);parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--resume',action='store_true');parser.add_argument('--resume-reason')
    parser.add_argument('--clean-storage-guard',action='store_true');args=parser.parse_args()
    if args.action=='prepare':prepare(args.root)
    elif args.action=='summarize':summarize(args.root)
    else:run(args.root,args.action,args.resume,args.resume_reason,args.clean_storage_guard)


if __name__=='__main__':main()
