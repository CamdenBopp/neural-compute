"""Resume registered work after clean storage pauses, never partial proposals."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from executable.experiment import save


def run(root):
    from executable.storage_maintenance import maintain
    root=Path(root);plan=json.loads((root/'plan.json').read_text())
    def recover(receipt,report):
        if report['free_after']>=192*1024**2 or not plan.get('transparent_storage_recovery'):return report['free_after']
        from executable.physical_compression import compress
        settings=plan['transparent_storage_recovery']
        try:
            result=compress(settings['root'],Path(str(receipt)+'-compression'),limit=settings.get('limit',200))
        except Exception as error:
            save(root/'storage-recovery-error.json',{'receipt':str(receipt),'error':str(error),
                 'scope':'No model action started by this recovery; inspect inventory/operations before further work.'})
            return 0
        return result['free_bytes_after']
    # Wait for the explicitly named prior orchestrator, not an inferred stale lock.
    if plan.get('wait_command'):
        while True:
            processes=subprocess.check_output(['ps','-axo','pid,command'],text=True)
            active=[line for line in processes.splitlines() if plan['wait_command'] in line]
            if not active:break
            save(root/'status.json',{'state':'waiting_for_prior_queue','processes':active})
            time.sleep(5)
    if plan.get('maintenance_cohort'):
        report=maintain(plan['maintenance_cohort'],root/'initial-idle-maintenance')
        free=recover(root/'initial-idle-maintenance',report)
        if free<192*1024**2:
            save(root/'status.json',{'state':'storage_wait','phase':'initial_maintenance','free_bytes':free})
            return
    if plan.get('preflight_command'):
        command=[sys.executable,'-B',*plan['preflight_command']]
        with (root/'preflight-tests.log').open('xb') as stream:
            result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT)
        save(root/'preflight-result.json',{'returncode':result.returncode,'command':command,
                                         'log_sha256':hashlib.sha256((root/'preflight-tests.log').read_bytes()).hexdigest()})
        if result.returncode:raise RuntimeError('Idle preflight checks failed; no model evaluation started')
    completed=[]
    for job in plan['jobs']:
        cohort=Path(job['cohort'])
        if hashlib.sha256((cohort/'plan.json').read_bytes()).hexdigest()!=job['plan_sha256']:
            raise ValueError('Registered scientific plan changed: '+job['id'])
        for attempt in range(plan.get('storage_resume_attempts',32)):
            state=json.loads((cohort/'status.json').read_text()) if (cohort/'status.json').exists() else {}
            if state.get('state')=='complete':
                for name in job['completion_files']:
                    path=cohort/name
                    if not path.is_file():raise ValueError('Completion evidence missing: '+str(path))
                    json.loads(path.read_text())
                completed.append(job['id']);break
            if state.get('state')=='storage_wait':
                receipt=root/f"{job['id']}-maintenance-{attempt:02}"
                report=maintain(cohort,receipt)
                free=recover(receipt,report)
                if free<192*1024**2:
                    save(root/'status.json',{'state':'storage_wait','job':job['id'],'completed':completed,
                                            'receipt':str(receipt),'free_bytes':free})
                    return
            elif state.get('state') not in [None,'generation_complete']:
                # A running status without its previous orchestrator is not a
                # reason to repeat a potentially completed stochastic action.
                raise RuntimeError('Inspect nonterminal prior cohort process/history: '+job['id'])
            if shutil.disk_usage(cohort).free<192*1024**2:
                save(root/'status.json',{'state':'storage_wait','job':job['id'],'completed':completed})
                return
            save(root/'status.json',{'state':'running','job':job['id'],'attempt':attempt,'completed':completed,
                                     'utc':datetime.now(timezone.utc).isoformat()})
            command=[sys.executable,'-B','-m',*job['command']]
            log=root/f"{job['id']}-attempt-{attempt:02}.log"
            with log.open('xb') as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT)
            state=json.loads((cohort/'status.json').read_text()) if (cohort/'status.json').exists() else {}
            if result.returncode and state.get('state')!='storage_wait':
                save(root/'status.json',{'state':'infrastructure_failed','job':job['id'],'returncode':result.returncode,'log':str(log)})
                raise RuntimeError('No automatic retry of infrastructure/model failure: '+job['id'])
        else:raise RuntimeError('Storage-resume limit reached; inspect receipts before further work')
    save(root/'status.json',{'state':'complete','completed':completed})


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True)
    run(parser.parse_args().root)
