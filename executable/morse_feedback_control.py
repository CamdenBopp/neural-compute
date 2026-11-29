"""Two additional queries: execution-feedback repair versus independent restarts."""
import argparse
from datetime import datetime,timezone
import json,shutil,subprocess,sys,tarfile
from pathlib import Path

from executable.controller_transfer import sha
from executable.experiment import save

PARENT=Path('artifacts/executable/request-diversity/morse-transfer-1')


def prepare(root):
    comparison=json.loads((PARENT/'comparison.json').read_text())
    if not comparison['complete'] or comparison['success']!=0:
        raise ValueError('Requires the completed seven-policy failed greedy diagnostic')
    actors=json.loads((PARENT/'plan.json').read_text())['actors']
    entries=[];root=Path(root);root.mkdir(parents=True,exist_ok=False)
    for actor in actors:
        parent=PARENT/actor['id'];original=json.loads((parent/'plan.json').read_text())
        job=original['jobs'][0];trial=parent/'trials'/job['id']
        metrics=json.loads((trial/'metrics.json').read_text());attempt=metrics['attempts'][0]
        # Never repair after the first development success or inspect sealed feedback.
        if len(metrics['attempts'])!=1 or attempt['development_passed'] or attempt.get('sealed'):
            raise ValueError('A parent reached the sealed stopping boundary')
        generated=json.loads((trial/'attempt-0/generation.json').read_text())
        feedback=json.loads((trial/'attempt-0/model_feedback.json').read_text())['text']
        for condition in ['execution-feedback','independent-restarts']:
            name=actor['id']+'-'+condition;target=root/name;target.mkdir()
            plan=json.loads(json.dumps(original));current=plan['jobs'][0]
            initial=json.loads((trial/'attempt-0/messages.json').read_text())
            if initial!=job['messages']:raise ValueError('Parent request drift')
            if [message['role'] for message in initial]!=['system','user']:
                raise ValueError('Restart baseline must contain only the public initial request')
            if condition=='execution-feedback':
                initial += [{'role':'assistant','content':generated['text']},
                            {'role':'user','content':'Repair the full program using this development feedback. Return a complete fenced program.\n'+feedback}]
            current.update(messages=initial,generation_seed=98002)
            for file in ['original-backend.c','instrumented-backend.c','protocol-data.c','stress-plan.json']:
                (target/file).write_bytes((parent/file).read_bytes())
            plan.update(registered_utc=datetime.now(timezone.utc).isoformat(),attempts=2,temperature=.7,top_p=.8,top_k=20,
                        repair_context='last' if condition=='execution-feedback' else 'restart',
                        repair_strategy='basic',repair_parent=str(trial),inherited_initial_tokens=generated['generated_tokens'],
                        inherited_first_pass=False,
                        scope='Post-hoc known-task diagnostic: two additional stochastic full-program queries after the same failed greedy parent. Feedback arm sees the actual failed response and development feedback; restart arm sees only the original public request on every query. Same actor, backend, data, messages, seeds and output budget; input lengths/FLOPs are not matched. No human source fix, sealed feedback, new training or checkpoint selection. Parent first-pass success remains zero; child first-query success is not global pass-at-one.')
            save(target/'plan.json',plan)
            entries.append({'id':name,'actor':actor['id'],'condition':condition,'parent_trial':str(trial),
                            'parent_generation_sha256':sha(trial/'attempt-0/generation.json'),
                            'parent_feedback_sha256':sha(trial/'attempt-0/model_feedback.json'),
                            'inherited_initial_tokens':generated['generated_tokens']})
    save(root/'plan.json',{'registered_utc':datetime.now(timezone.utc).isoformat(),'entries':entries,
                           'parent_comparison_sha256':sha(PARENT/'comparison.json'),
                           'policy':'All seven policies in both conditions, two new queries maximum, seeds98002/98003, temperature0.7/top-p0.8/top-k20,3600 output tokens each. Stop on first development success and inspect sealed once, even if sealed fails. Complete all generations before any stress. Shared parent is one reused greedy proposal, not resampled or charged as new physical work.',
                           'interpretation':'At most three total proposals along each path including the inherited failed parent. Reused known task and seven policies, not seven independent algorithms. Feedback and restart arms differ in failed-source context and input budget as well as feedback; a gain would support this repair policy, not isolate numerical feedback alone.'})
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(json.dumps({'root':str(root),'conditions':len(entries),'new_queries_max':2*len(entries)}),flush=True)


def run(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text());completed=[]
    if sha(PARENT/'comparison.json')!=plan['parent_comparison_sha256']:raise ValueError('Registered parent comparison changed')
    for entry in plan['entries']:
        target=root/entry['id'];registered=json.loads((target/'plan.json').read_text());job=registered['jobs'][0]
        parent=Path(entry['parent_trial'])/'attempt-0'
        if sha(parent/'generation.json')!=entry['parent_generation_sha256'] or sha(parent/'model_feedback.json')!=entry['parent_feedback_sha256']:
            raise ValueError('Inherited failed proposal or feedback changed')
        metrics=target/'trials'/job['id']/'metrics.json'
        summary=target/'summary.json'
        complete=metrics.exists() and summary.exists() and json.loads(summary.read_text())['completed']==1
        if not complete:
            if (target/'generation.log').exists():raise RuntimeError('Inspect partial history/process before explicit recovery: '+entry['id'])
            if shutil.disk_usage(root).free<192*1024**2:
                save(root/'status.json',{'state':'storage_wait','next':entry['id'],'completed':completed})
                raise RuntimeError('Insufficient space; no new proposal started')
            save(root/'status.json',{'state':'running','current':entry['id'],'completed':completed})
            with (target/'generation.log').open('xb') as log:
                result=subprocess.run([sys.executable,'-B','-m','executable.morse_controller','run','--root',str(target)],stdout=log,stderr=subprocess.STDOUT)
            if result.returncode:raise RuntimeError('Repair-control infrastructure failed: '+entry['id'])
        completed.append(entry['id'])
    save(root/'status.json',{'state':'generation_complete','completed':completed,
                           'scope':'Stress and paired-result analysis are separate; no coverage claim yet.'})
    finish(root)


def finish(root):
    from executable.morse_stress import duration_ms
    root=Path(root);plan=json.loads((root/'plan.json').read_text());required=64*1024**2
    for entry in plan['entries']:
        target=root/entry['id'];summary=json.loads((target/'summary.json').read_text())
        if summary['completed']!=1:raise ValueError('Complete all registered generations before stress')
        if (target/'stress/summary.json').exists():continue
        messages=json.loads((target/'stress-plan.json').read_text())['messages']
        required+=summary['success']*sum(int(duration_ms(m)*8*6)+65536 for m in messages)
    if shutil.disk_usage(root).free<required:
        save(root/'status.json',{'state':'storage_wait','next':'stress','required_bytes':required})
        raise RuntimeError('Insufficient space for registered stress outputs; no new stress execution started')
    for entry in plan['entries']:
        target=root/entry['id']
        if (target/'stress/summary.json').exists():continue
        if (target/'stress').exists():raise RuntimeError('Inspect partial stress history before recovery: '+entry['id'])
        with (target/'stress.log').open('xb') as log:
            result=subprocess.run([sys.executable,'-B','-m','executable.morse_stress','run','--root',str(target)],stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError('Repair-control stress infrastructure failed: '+entry['id'])
    publication=[]
    from executable.experiment import retain
    for entry in plan['entries']:
        target=root/entry['id'];registered=json.loads((target/'plan.json').read_text());job=registered['jobs'][0]
        trial=target/'trials'/job['id'];metrics=json.loads((trial/'metrics.json').read_text())
        stress=json.loads((target/'stress/summary.json').read_text())
        accepted=metrics['success'] and stress['audited']==1 and all(c['passed']==c['total'] for c in stress['controllers'])
        library_entry=None
        if accepted:
            save(trial/'evaluation-contract.json',{'text_exact':'DONE'})
            library_entry=retain(trial,'artifacts/executable/library')
        publication.append({'condition':entry['id'],'acceptance_success':metrics['success'],'all_registered_stress_passed':bool(accepted),'library_entry':library_entry})
    save(root/'library-publication.json',{'entries':publication,'scope':'Finite acceptance primary outcomes unchanged. Publish only controllers that also pass every registered stress message; supplied native backend and adapted actor remain explicit. Default standalone SFT exclusions unchanged.'})
    summarize(root)
    save(root/'status.json',{'state':'complete','completed':[entry['id'] for entry in plan['entries']]})


def summarize(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text());rows=[];checks=[]
    for entry in plan['entries']:
        target=root/entry['id'];registered=json.loads((target/'plan.json').read_text());job=registered['jobs'][0]
        parent=Path(entry['parent_trial']);trial=target/'trials'/job['id']
        metrics=json.loads((trial/'metrics.json').read_text());original=json.loads((parent/'attempt-0/generation.json').read_text())
        expected_manifest=json.loads((parent/'evaluation_manifest.json').read_text())
        if json.loads((trial/'evaluation_manifest.json').read_text())!=expected_manifest:raise ValueError('Acceptance messages changed')
        if len(metrics['attempts'])>2:raise ValueError('Extra repair query')
        for attempt in metrics['attempts']:
            directory=trial/f"attempt-{attempt['attempt']}";g=json.loads((directory/'generation.json').read_text())
            expected={k:original.get(k) for k in ['model_revision','chat_template_sha256','adapter_weights_sha256']}
            expected.update(seed=98002+attempt['attempt'],temperature=.7,top_p=.8,top_k=20,max_tokens=3600)
            if any(g.get(k)!=v for k,v in expected.items()):raise ValueError('Actor or sampler drift')
            messages=json.loads((directory/'messages.json').read_text());initial=json.loads((parent/'attempt-0/messages.json').read_text())
            if messages[:2]!=initial:raise ValueError('Public initial request changed')
            if entry['condition']=='independent-restarts' and messages!=initial:raise ValueError('Restart received feedback')
        stress=json.loads((target/'stress/summary.json').read_text())
        rows.append({'actor':entry['actor'],'condition':entry['condition'],'inherited_first_pass':False,
                     'success_by_total_three_queries':metrics['success'],'new_queries':len(metrics['attempts']),
                     'inherited_tokens':entry['inherited_initial_tokens'],'new_tokens':metrics['total_generated_tokens'],
                     'total_path_tokens':entry['inherited_initial_tokens']+metrics['total_generated_tokens'],
                     'stress_audited':stress['audited'],'stress_passed':sum(c['passed'] for c in stress['controllers']),
                     'stress_total':sum(c['total'] for c in stress['controllers']),
                     'metrics_sha256':sha(trial/'metrics.json')})
        checks.append({'condition':entry['id'],'registered_actor_sampler_and_public_request':True,'identical_acceptance_manifest':True,
                       'no_feedback_in_restart':entry['condition']=='independent-restarts'})
    result={'complete':True,'rows':rows,'checks':checks,
            'scope':plan['interpretation'],'primary_endpoint':'Accepted within the inherited greedy proposal plus at most two additional queries. First new query is not original pass-at-one. Stress is separate, post-generation, with no repair feedback.'}
    save(root/'comparison.json',result)
    print(json.dumps({'complete':True,'conditions':len(rows),'success':sum(r['success_by_total_three_queries'] for r in rows)}),flush=True)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run','finish','summarize']);parser.add_argument('--root',type=Path,required=True)
    args=parser.parse_args();{'prepare':prepare,'run':run,'finish':finish,'summarize':summarize}[args.action](args.root)
