"""Small pre-registered source-visibility × diagnosis-policy Morse diagnostic."""
import argparse
from datetime import datetime,timezone
import json,subprocess,sys,tarfile
from pathlib import Path

from executable.experiment import save
from executable.controller_transfer import sha
from executable.contract_observer import INTERNAL_SYMBOLS

PARENT=Path('artifacts/executable/morse-controller/public-data-1')
OBSERVER=Path('artifacts/executable/morse-controller/state-feedback-1')
CASES=['opaque-basic','visible-basic','opaque-diagnose','visible-diagnose']


def prepare(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    public=json.loads((PARENT/'plan.json').read_text());observer=json.loads((OBSERVER/'plan.json').read_text())
    source=(PARENT/'original-backend.c').read_text()
    save(root/'plan.json',{'registered_utc':datetime.now(timezone.utc).isoformat(),'cases':CASES,
         'factors':['underlying linked helper implementation visible versus contract only','brief plan/diagnosis before code versus code-only basic repair'],
         'common':'Same task6201, public C lookup data, numerical model/template, sampler, generation seeds102001..102003, three proposals, observed failure-state backend, media and finish acceptance, and pre-existing stress messages.',
         'scope':'Post-hoc one-task diagnostic, not novel algorithm discovery, multiple independent tasks or a parameter-count experiment. No Morse encoder implementation or human source repair is supplied. Four conditions are frozen before any condition runs.'})
    for case in CASES:
        target=root/case;target.mkdir();plan=json.loads(json.dumps(public));job=plan['jobs'][0]
        if case.startswith('visible'):
            job['messages'][1]['content']='Read-only underlying guest library implementation; it is already linked. Do not copy its definitions or access its private variables in your controller. Trusted observation code is not shown; it preserves successful calls and reports rejected arguments. Public bindings remain NC_F0=623, NC_F1=1421.\n```c\n'+source+'\n```\nCURRENT TASK:\n'+job['messages'][1]['content']
        diagnosis=case.endswith('diagnose')
        if diagnosis:
            job['messages'][0]['content']+='\nBefore the fenced controller, briefly explain your plan to satisfy the public contract. On repair queries, first diagnose the concrete supplied execution/compilation failure, then return the corrected complete fenced C controller. Do not omit the program.'
        for name in ['original-backend.c','protocol-data.c','stress-plan.json']:(target/name).write_bytes((PARENT/name).read_bytes())
        (target/'instrumented-backend.c').write_bytes((OBSERVER/'instrumented-backend.c').read_bytes())
        plan.update(registered_utc=datetime.now(timezone.utc).isoformat(),parent=str(PARENT),factorial_case=case,
            feedback_detail='trace',internal_symbols=INTERNAL_SYMBOLS,instrumented_sha256=observer['instrumented_sha256'],
            repair_strategy='diagnose' if diagnosis else 'basic',
            scope='Source visibility and diagnosis-policy diagnostic: '+case+'. All four conditions share the same native observed backend and public lookup data. No algorithm implementation is supplied. One reused task; not untouched generalization or weight-level learning.')
        save(target/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    # Check the common quantities across every condition before scoring anything.
    plans=[json.loads((root/case/'plan.json').read_text()) for case in CASES]
    common=['model_manifest','model_manifest_sha256','backend_sha256','instrumented_sha256','attempts','temperature','top_p','top_k','provided_data','feedback_detail']
    assert all(all(p[k]==plans[0][k] for k in common) for p in plans)
    assert all(all(p['jobs'][0][k]==plans[0]['jobs'][0][k] for k in ['spec','development','sealed','generation_seed']) for p in plans)
    save(root/'matched-input-check.json',{'shared_plan_fields':common,'shared_job_fields':['spec','development','sealed','generation_seed'],'all_matched':True,'changed':'Only declared source visibility and plan/diagnosis policy.'})
    print(root,flush=True)


def run(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text());completed=[]
    for case in plan['cases']:
        target=root/case;command=[sys.executable,'-B','-m','executable.morse_controller','run','--root',str(target)]
        save(root/'status.json',{'state':'running','current':case,'completed':completed})
        with (target/'acquisition.log').open('xb') as log:result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:
            save(root/'status.json',{'state':'failed','current':case,'returncode':result.returncode,'completed':completed});raise RuntimeError('Condition infrastructure failed')
        completed.append(case)
    # No stress result can influence a later factorial generation condition.
    for case in plan['cases']:
        target=root/case
        with (target/'stress.log').open('xb') as log:
            result=subprocess.run([sys.executable,'-B','-m','executable.morse_stress','run','--root',str(target)],stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError('Stress infrastructure failed: '+case)
    save(root/'status.json',{'state':'complete','completed':completed});summarize(root)


def summarize(root):
    root=Path(root);rows=[]
    for case in CASES:
        target=root/case;path=target/'trials/6201/metrics.json'
        if not path.exists():continue
        metrics=json.loads(path.read_text());details=[]
        for attempt in metrics['attempts']:
            directory=path.parent/f"attempt-{attempt['attempt']}";generation=json.loads((directory/'generation.json').read_text());feedback=attempt['feedback']
            details.append({'attempt':attempt['attempt'],'tokens':generation['generated_tokens'],'truncated':generation['hit_token_cap'],
                            'compiled':bool(feedback.get('compilation',{}).get('ok')),'error':feedback.get('error'),
                            'development_passed':attempt['development_passed'],'development_errors':[x['verification'].get('error') for x in feedback.get('development',[])]})
        stress=target/'stress/summary.json'
        rows.append({'case':case,'success':metrics['success'],'proposals':len(details),'compiled':sum(x['compiled'] for x in details),'tokens':sum(x['tokens'] for x in details),'details':details,
                     'stress':json.loads(stress.read_text()) if stress.exists() else None})
    save(root/'comparison.json',{'complete':len(rows)==len(CASES) and all(row['stress'] is not None for row in rows),'rows':rows,'scope':'Four conditions on one observed task; no pooled generalization or architectural superiority claim.'})
    print(json.dumps([{k:v for k,v in row.items() if k not in ['details','stress']} for row in rows]),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run','summarize']);parser.add_argument('--root',type=Path,required=True);args=parser.parse_args()
    {'prepare':prepare,'run':run,'summarize':summarize}[args.action](args.root)
