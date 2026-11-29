"""Compare identical caller-domain prompts with and without compiler diagnostics."""
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys


def main():
    plan_path=Path('artifacts/executable/pulse-contract/plan.json');plan=json.loads(plan_path.read_text())
    root=plan_path.parent/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir();records=[]
    for arm in plan['arms']:
        command=[sys.executable,'-m','executable.experiment','--preset',plan['preset'],'--model-manifest',plan['model_manifest'],
            '--only','invented-visual','--seeds',str(plan['task_seed']),'--generation-seed',str(plan['generation_seed']),
            '--attempts',str(plan['attempts']),'--repair-context','last','--component',plan['component'],
            '--component-only-output','--pulse-contract',arm]
        with (root/(arm+'.log')).open('w') as log:process=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        if process.returncode:raise RuntimeError('Process failed; inspect '+str(root/(arm+'.log')))
        run=Path((root/(arm+'.log')).read_text().strip().splitlines()[-1])
        records.append({'arm':arm,'run':str(run),'command':command,'summary':json.loads((run/'summary.json').read_text())})
        (root/'arms.json').write_text(json.dumps(records,indent=2)+'\n')
        print(json.dumps({'arm':arm,'run':str(run),'success':records[-1]['summary']['repair_or_first_success']}),flush=True)
    first=[Path(record['run'])/f"{plan['task_seed']}-invented-visual/attempt-0" for record in records]
    same_prompt=(first[0]/'messages.json').read_bytes()==(first[1]/'messages.json').read_bytes()
    same_response=json.loads((first[0]/'generation.json').read_text())['text']==json.loads((first[1]/'generation.json').read_text())['text']
    (root/'summary.json').write_text(json.dumps({'plan':str(plan_path),'arms':records,'identical_initial_prompt':same_prompt,'identical_initial_response':same_response,
        'scope':'Single selected-case interface study. Static diagnostics are not runtime checking or proof of all preconditions.'},indent=2)+'\n')
    assert same_prompt
    print(root,flush=True)


if __name__=='__main__':main()
