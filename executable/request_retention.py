"""Matched historical-request retention for all final diversity checkpoints."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

from executable.controller_transfer import MODEL, sha
from executable.experiment import save


def prepare(root):
    root=Path(root)
    prospective=Path('artifacts/executable/request-diversity/prospective-1')
    actors=json.loads((prospective/'plan.json').read_text())['actors']
    pilot=Path('artifacts/executable/retention/pilot-1')
    clarified=Path('artifacts/executable/retention/snapshot-contract-1')
    plan=json.loads((pilot/'plan.json').read_text())
    echo=json.loads((clarified/'plan.json').read_text())
    jobs=[];baselines={};checks=[]
    model=json.loads(MODEL.read_text())
    for job in plan['jobs']:
        if job['family']=='echo':
            selected=next(j for j in echo['jobs'] if j['name']==job['name'])
            source=clarified/'base'/job['name']
        else:
            selected=job;source=pilot/'base'/job['name']
        generation=json.loads((source/'attempt-0/generation.json').read_text())
        if generation['adapter'] is not None or generation['model_revision']!=model['revision']:
            raise ValueError('Wrong frozen actor')
        if generation['chat_template_sha256']!=model['tokenizer_override']['template_sha256']:
            raise ValueError('Baseline tokenizer mismatch')
        if any(generation[k]!=v for k,v in {'temperature':.7,'top_p':.8,'top_k':20,'seed':selected['generation_seed']}.items()):
            raise ValueError('Baseline sampler mismatch')
        if json.loads((source/'spec.json').read_text())!=selected['spec']:
            raise ValueError('Baseline specification mismatch')
        prompt=source/'attempt-0/messages.json'
        jobs.append(dict(selected,frozen_prompt=str(prompt),frozen_prompt_sha256=sha(prompt)))
        baselines[job['name']]=source
        checks.append({'job':job['name'],'base_trial':str(source),'generation_sha256':sha(source/'attempt-0/generation.json'),
                       'messages_sha256':sha(prompt),'evaluation_manifest_sha256':sha(source/'evaluation_manifest.json')})
    root.mkdir(parents=True,exist_ok=False)
    for actor in actors:
        target=root/actor['id'];target.mkdir();(target/'base').mkdir()
        if sha(Path(actor['adapter'])/'adapters.safetensors')!=actor['adapter_sha256']:
            raise ValueError('Final adapter changed')
        for name,source in baselines.items():
            (target/'base'/name).symlink_to(source.resolve(),target_is_directory=True)
        current=dict(plan,jobs=jobs,adapter=actor['adapter'],adapter_sha256=actor['adapter_sha256'],
                     registered_utc=datetime.now(timezone.utc).isoformat(),
                     scope='Post-hoc matched retention on 18 historical requests, all six final adapters, no repair or source-changing selection. Three stochastic proposals per fixed family; not 18 independent task definitions. Echo uses the corrected non-consuming snapshot documentation. Frozen baseline outputs are reused, not fresh samples or matched timing measurements.',
                     interpretation='Base-only success flags possible interference. Base failures cannot establish forgetting. This selected diagnostic does not estimate a population forgetting rate or test long-term accumulation.')
        current.pop('input_snapshot_docs',None)
        save(target/'plan.json',current);save(target/'baseline-reuse.json',{'checks':checks})
    save(root/'plan.json',{'registered_utc':datetime.now(timezone.utc).isoformat(),'actors':actors,'jobs':jobs,'baseline_checks':checks,
                           'policy':'All final adapters; fixed historical requests, one proposal, no feedback-driven repair. Same baseline prompts/specifications/samplers. Existing single7101 predictions are not silently counted as a new independent sample.'})
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(json.dumps({'root':str(root),'adapters':len(actors),'requests_per_adapter':len(jobs)}),flush=True)


def run(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text());completed=[]
    for actor in plan['actors']:
        target=root/actor['id']
        complete=all((target/'adapted'/job['name']/'metrics.json').exists() for job in plan['jobs'])
        if not complete:
            resume=(target/'adapted').exists()
            if resume:
                from executable.retention import clean_storage_pause
                if not (target/'storage-pause.json').exists():raise RuntimeError('Inspect partial retention process/history before explicit recovery: '+actor['id'])
                clean_storage_pause(target)
            if shutil.disk_usage(root).free<192*1024**2:
                save(root/'status.json',{'state':'storage_wait','next':actor['id'],'completed':completed})
                raise RuntimeError('Insufficient space; no new retention generation started')
            save(root/'status.json',{'state':'running','current':actor['id'],'completed':completed})
            command=[sys.executable,'-B','-m','executable.retention','adapted','--root',str(target),'--clean-storage-guard']
            if resume:command+=['--resume','--resume-reason','Validated clean pause before an unstarted registered request; completed actions are not sampled again.']
            prior_marker=(target/'storage-pause.json').stat() if resume else None
            log=target/'evaluation.log' if not resume else target/f"evaluation-resume-{len(list((target/'storage-pauses').glob('*.json'))) if (target/'storage-pauses').exists() else 0}.log"
            with log.open('xb') as stream:
                result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT)
            if result.returncode:
                if (target/'storage-pause.json').exists():
                    current_marker=(target/'storage-pause.json').stat()
                    if prior_marker and (prior_marker.st_ino,prior_marker.st_mtime_ns)==(current_marker.st_ino,current_marker.st_mtime_ns):
                        raise RuntimeError('Prior pause was not consumed; inspect preflight/model failure without retrying: '+actor['id'])
                    from executable.retention import clean_storage_pause
                    marker=clean_storage_pause(target)
                    save(root/'status.json',{'state':'storage_wait','next':actor['id'],'completed':completed,
                                            'clean_request_pause':marker,'scope':'No incomplete or completed neural action is automatically sampled again.'})
                    raise RuntimeError('Clean retention storage pause: '+actor['id'])
                raise RuntimeError('Retention infrastructure failed: '+actor['id'])
        with (target/'comparison.log').open('ab') as log:
            result=subprocess.run([sys.executable,'-B','-m','executable.retention','summarize','--root',str(target)],stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError('Retention comparison failed: '+actor['id'])
        completed.append(actor['id'])
    save(root/'status.json',{'state':'complete','completed':completed})


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run']);parser.add_argument('--root',type=Path,required=True)
    args=parser.parse_args();(prepare if args.action=='prepare' else run)(args.root)
