"""Registered structural-transfer diagnostic; no Morse targets in training."""
import argparse
from datetime import datetime,timezone
import json,subprocess,sys,tarfile,shutil
from pathlib import Path

from executable.experiment import save
from executable.controller_transfer import MODEL,sha

PUBLIC=Path('artifacts/executable/morse-controller/public-data-1')
OBSERVED=Path('artifacts/executable/morse-controller/state-feedback-1')


def prepare(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    actors=[{'id':'base','adapter':None}];seen=set()
    for study,label in [('pilot-1','alternating'),('order-control-1','aligned')]:
        parent=Path('artifacts/executable/request-diversity')/study
        status=json.loads((parent/'training-status.json').read_text())
        if status['state']!='complete':raise ValueError('Complete all registered training first')
        for actor in status['completed']:
            key=(actor['variant'],actor['seed']) if actor['variant']=='single' else (label,actor['seed'])
            if key in seen:continue
            seen.add(key);name=(actor['variant'] if actor['variant']=='single' else label)+'-'+str(actor['seed'])
            actors.append({'id':name,'adapter':actor['adapter'],'adapter_sha256':sha(Path(actor['adapter'])/'adapters.safetensors'),'training_study':str(parent)})
    template=json.loads((PUBLIC/'plan.json').read_text());observed=json.loads((OBSERVED/'plan.json').read_text())
    for actor in actors:
        target=root/actor['id'];target.mkdir();plan=json.loads(json.dumps(template));job=plan['jobs'][0];job['generation_seed']=98001
        for name in ['original-backend.c','protocol-data.c','stress-plan.json']:(target/name).write_bytes((PUBLIC/name).read_bytes())
        (target/'instrumented-backend.c').write_bytes((OBSERVED/'instrumented-backend.c').read_bytes())
        plan.update(model_manifest=str(MODEL),model_manifest_sha256=sha(MODEL),adapter=actor['adapter'],adapter_sha256=actor.get('adapter_sha256'),
            registered_utc=datetime.now(timezone.utc).isoformat(),attempts=1,temperature=0,top_p=1,top_k=0,feedback_detail='trace',
            internal_symbols=observed['internal_symbols'],instrumented_sha256=observed['instrumented_sha256'],
            scope='One greedy no-repair Morse structural-transfer diagnostic with public C lookup data and a supplied native pulse backend. Same task/messages and sampler across frozen base and all six final adapters. No Morse targets in these visual-controller training corpora. One known pretraining algorithm and one reused task, not novel algorithm discovery, raw PCM synthesis or a broad generalization rate.')
        save(target/'plan.json',plan)
    save(root/'plan.json',{'registered_utc':datetime.now(timezone.utc).isoformat(),'actors':actors,
        'scope':'Post-hoc structural diagnostic registered after preliminary fixed-graph audio diagnostic observations, before any Morse generation by these policies. Every actor is included regardless of earlier performance. Variable Morse word lengths, normalization and replacement gaps exceed the fixed three-bit training graph.',
        'policy':'One candidate per actor, no repair or selection. Same six acceptance messages and pre-existing61-message stress plan. Complete all actor generations before stress. No feedback is used for further training.'})
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for source in Path('executable').glob('*.py'):archive.add(source,arcname=str(source))
    print(json.dumps({'root':str(root),'actors':len(actors)}),flush=True)


def run(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text());completed=[]
    for actor in plan['actors']:
        target=root/actor['id']
        job=json.loads((target/'plan.json').read_text())['jobs'][0]
        metrics=target/'trials'/job['id']/'metrics.json'
        # No automatic retry of a partial proposal. Fully completed actors can
        # be re-summarized without sampling another candidate.
        summary=target/'summary.json'
        if metrics.exists() and summary.exists() and json.loads(summary.read_text())['completed']==1:
            completed.append(actor['id']);continue
        if (target/'generation.log').exists():raise RuntimeError('Inspect partial Morse history/process before recovery: '+actor['id'])
        if shutil.disk_usage(root).free<192*1024**2:
            save(root/'status.json',{'state':'storage_wait','next':actor['id'],'completed':completed})
            raise RuntimeError('Insufficient space; no new Morse generation started')
        save(root/'status.json',{'state':'running','current':actor['id'],'completed':completed})
        with (target/'generation.log').open('xb') as log:
            result=subprocess.run([sys.executable,'-B','-m','executable.morse_controller','run','--root',str(target)],stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError('Morse transfer infrastructure failed: '+actor['id'])
        completed.append(actor['id'])
    from executable.morse_stress import duration_ms
    required=64*1024**2
    for actor in plan['actors']:
        target=root/actor['id']
        if (target/'stress/summary.json').exists():continue
        summary=json.loads((target/'summary.json').read_text())
        messages=json.loads((target/'stress-plan.json').read_text())['messages']
        # Raw float PCM plus 16-bit WAV, with conservative per-case metadata.
        required+=summary['success']*sum(int(duration_ms(message)*8*6)+65536 for message in messages)
    if shutil.disk_usage(root).free<required:
        save(root/'status.json',{'state':'storage_wait','next':'stress','completed':completed,'required_bytes':required})
        raise RuntimeError('Insufficient space for registered Morse stress outputs; no stress case started')
    for actor in plan['actors']:
        target=root/actor['id']
        if (target/'stress/summary.json').exists():continue
        if (target/'stress').exists():raise RuntimeError('Inspect partial stress execution before recovery: '+actor['id'])
        with (target/'stress.log').open('xb') as log:
            result=subprocess.run([sys.executable,'-B','-m','executable.morse_stress','run','--root',str(target)],stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError('Morse stress infrastructure failed: '+actor['id'])
    save(root/'status.json',{'state':'complete','completed':completed})


def summarize(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text())
    if json.loads((root/'status.json').read_text())['state']!='complete':raise ValueError('Finish every actor and stress audit first')
    rows=[];checks=[];reference=None
    model=json.loads(MODEL.read_text())
    for actor in plan['actors']:
        target=root/actor['id'];registered=json.loads((target/'plan.json').read_text());job=registered['jobs'][0]
        trial=target/'trials'/job['id'];metrics=json.loads((trial/'metrics.json').read_text())
        if len(metrics['attempts'])!=1:raise ValueError('One-candidate budget changed')
        generation=json.loads((trial/'attempt-0/generation.json').read_text())
        expected={'model_revision':model['revision'],'chat_template_sha256':model['tokenizer_override']['template_sha256'],
                  'seed':98001,'temperature':0,'top_p':1,'top_k':0,'max_tokens':3600,
                  'adapter_weights_sha256':actor.get('adapter_sha256')}
        if any(generation.get(k)!=v for k,v in expected.items()):raise ValueError('Actor/sampler drift: '+actor['id'])
        inputs={'messages':json.loads((trial/'attempt-0/messages.json').read_text()),
                'prompt_token_ids':generation['prompt_token_ids'],'spec':json.loads((trial/'spec.json').read_text()),
                'evaluation_manifest':json.loads((trial/'evaluation_manifest.json').read_text()),
                'backend_sha256':sha(target/'instrumented-backend.c'),'public_data_sha256':sha(target/'protocol-data.c'),
                'stress_plan_sha256':sha(target/'stress-plan.json')}
        if inputs['messages']!=job['messages'] or inputs['spec']!=job['spec']:raise ValueError('Registered input differs')
        if reference is None:reference=inputs
        elif inputs!=reference:raise ValueError('Policy inputs differ: '+actor['id'])
        checks.append({'actor':actor['id'],'identical_inputs_and_prompt_ids':True,'registered_actor_and_sampler':True})
        attempt=metrics['attempts'][0];feedback=attempt['feedback'];compilation=feedback.get('compilation',{})
        stress=json.loads((target/'stress/summary.json').read_text())
        rows.append({'actor':actor['id'],'success':metrics['success'],'generated_tokens':generation['generated_tokens'],
                     'hit_token_cap':generation['hit_token_cap'],'compiled':bool(compilation.get('ok')),
                     'error':feedback.get('error'),'development_errors':[x['verification'].get('error') for x in feedback.get('development',[])],
                     'sealed_errors':[x['verification'].get('error') for x in attempt.get('sealed',[])],
                     'stress_controllers_audited':stress['audited'],
                     'stress_passed':sum(c['passed'] for c in stress['controllers']),
                     'stress_total':sum(c['total'] for c in stress['controllers']),
                     'generation_sha256':sha(trial/'attempt-0/generation.json'),'metrics_sha256':sha(trial/'metrics.json')})
    result={'complete':True,'policies':len(rows),'success':sum(r['success'] for r in rows),
            'compiled':sum(r['compiled'] for r in rows),'truncated':sum(r['hit_token_cap'] for r in rows),
            'rows':rows,'matched_input_checks':checks,
            'scope':'One reused known Morse task, one greedy candidate per policy, public lookup data and provided native audio backend. No repair or Morse training targets. No accepted controller means zero stress coverage, not successful validation of the61-message input class. This structural diagnostic also changes protocol, normalization and request form relative to the fixed-three-bit study; it does not isolate one structural factor.'}
    save(root/'comparison.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','matched_input_checks']}),flush=True)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run','summarize']);parser.add_argument('--root',type=Path,required=True);args=parser.parse_args()
    {'prepare':prepare,'run':run,'summarize':summarize}[args.action](args.root)
