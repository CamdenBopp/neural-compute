"""Execute the fixed-budget repair-versus-restart policy comparison."""
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys


def main():
    plan_path=Path('artifacts/executable/restart-search/plan.json');plan=json.loads(plan_path.read_text())
    root=plan_path.parent/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir()
    records=[]
    for arm in plan['arms']:
        command=[sys.executable,'-m','executable.experiment','--preset',plan['preset'],'--model-manifest',plan['model_manifest'],
            '--only','invented-visual','--seeds',str(plan['task_seed']),'--generation-seed',str(plan['generation_seed']),
            '--attempts',str(plan['attempts']),'--repair-context',arm]
        with (root/(arm+'.log')).open('w') as log:
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError('Process failed; preserved log: '+str(root/(arm+'.log')))
        run=Path((root/(arm+'.log')).read_text().strip().splitlines()[-1])
        records.append({'arm':arm,'command':command,'run':str(run),'summary':json.loads((run/'summary.json').read_text())})
        (root/'arms.json').write_text(json.dumps(records,indent=2)+'\n')
        print(json.dumps({'arm':arm,'run':str(run),'success':records[-1]['summary']['repair_or_first_success']}),flush=True)
    attempts=[Path(record['run'])/f"{plan['task_seed']}-invented-visual"/'attempt-0' for record in records]
    same_prompt=(attempts[0]/'messages.json').read_bytes()==(attempts[1]/'messages.json').read_bytes()
    same_response=json.loads((attempts[0]/'generation.json').read_text())['text']==json.loads((attempts[1]/'generation.json').read_text())['text']
    result={'plan':str(plan_path),'arms':records,'identical_initial_prompt':same_prompt,'identical_initial_response':same_response,
            'caution':'Single-task policy probe. Same proposal budget, different feedback/context and token costs. Stop-on-first-dev-success avoids held-out oracle retries.'}
    (root/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    assert same_prompt, 'Initial conditions differ; inspect summary'
    print(root,flush=True)


if __name__=='__main__':main()
