"""Execute the preregistered text-subgoal pilot, preserving every independent run."""
import json
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

import numpy as np
from executable.runtime import execute
from executable.verifiers import verify

ROOT=Path('artifacts/executable/subgoal-curriculum')


def save(path,value):
    path.write_text(json.dumps(value,indent=2)+'\n')


def main():
    plan=json.loads((ROOT/'plan.json').read_text())
    session=ROOT/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    session.mkdir()
    records=[]
    def run(name,kind,seeds,reference=None):
        command=[sys.executable,'-m','executable.experiment','--preset',plan['preset'],
                 '--model-manifest',plan['model_manifest'],'--attempts',str(plan['attempts']),
                 '--only',kind,'--seeds',*map(str,seeds)]
        if reference:command+=['--library-source',str(reference)]
        record={'name':name,'command':command,'status':'running'}
        records.append(record);save(session/'steps.json',records)
        with (session/(name+'.log')).open('w') as log:
            process=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        record['returncode']=process.returncode
        if process.returncode:
            record['status']='failed_process';save(session/'steps.json',records)
            raise RuntimeError('Stage process failed: '+name)
        run_root=Path((session/(name+'.log')).read_text().strip().splitlines()[-1])
        record.update(status='completed',run=str(run_root),summary=json.loads((run_root/'summary.json').read_text()))
        save(session/'steps.json',records)
        print(json.dumps({'stage':name,'run':str(run_root),'summary':record['summary']['repair_or_first_success']}),flush=True)
        return run_root
    primary=plan['primary_seed']
    run('audio-control','invented-audio',[primary])
    run('visual-control','invented-visual',[primary])
    acquired=run('text-acquisition','invented-text',[primary,*plan['secondary_acquisition_seeds']])
    trial=acquired/f'{primary}-invented-text'
    metrics=json.loads((trial/'metrics.json').read_text())
    if metrics['success']:
        selected=trial/f"attempt-{metrics['attempts'][-1]['attempt']}"
        reference=selected/'program.c'
        if not reference.exists():raise RuntimeError('Primary reference is not C; preserve acquisition without inventing a translation')
        run('audio-with-text-reference','invented-audio',[primary],reference)
        run('visual-with-text-reference','invented-visual',[primary],reference)
        rng=np.random.default_rng(7401)
        probes=list('ABCD')+[a+b for a in 'ABCD' for b in 'ABCD']
        probes+=[''.join(rng.choice(list('ABCD'),length)) for length in [7,16,64,257,1024,4096]]
        evaluation=json.loads((trial/'evaluation_manifest.json').read_text())
        assert not set(probes)&set(evaluation['development']+evaluation['sealed'])
        spec=json.loads((trial/'spec.json').read_text());tests=[]
        for index,message in enumerate(probes):
            target=session/'text-stress'/str(index)
            result=execute(selected/'program.wasm',message,target,seed=7401)
            verdict=verify(target,spec,message,result);save(target/'verification.json',verdict)
            tests.append({'message':message,'length':len(message),'execution':result,'verification':verdict})
        save(session/'text-stress.json',{'source_trial':str(trial),'tests':tests,'passed':sum(t['verification']['passed'] for t in tests),'total':len(tests),'scope':'Finite fresh pair and length probes, not proof over all inputs.'})
    else:
        save(session/'transfer-not-run.json',{'reason':'Primary text acquisition failed. Secondary successes do not replace the preregistered primary condition.'})
    save(session/'finished.json',{'status':'complete','utc':datetime.now(timezone.utc).isoformat(),'primary_text_success':metrics['success']})
    print(session,flush=True)


if __name__=='__main__':main()
