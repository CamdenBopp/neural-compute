"""Registered full-encoder follow-up after verified segment acquisition."""
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys


def main():
    plan_path=Path('artifacts/executable/segment-acquisition/follow-up-plan.json');plan=json.loads(plan_path.read_text())
    stress=Path('artifacts/executable/segment-acquisition/stress-20261124T164037413063Z/summary.json')
    check=json.loads(stress.read_text())
    assert check['parameter_passed']==check['parameter_total']==24 and check['sequence_passed']
    root=plan_path.parent/('follow-up-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));root.mkdir()
    records=[]
    for arm in plan['arms']:
        command=[sys.executable,'-m','executable.experiment','--preset',plan['preset'],'--only','invented-visual',
            '--seeds',str(plan['task_seed']),'--generation-seed',str(plan['generation_seed']),'--attempts',str(plan['attempts']),
            '--repair-context',plan['repair_context'],'--component',plan['primary_component']]
        if arm=='segment-only':command+=['--component-only-output']
        with (root/(arm+'.log')).open('w') as log:process=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        if process.returncode:raise RuntimeError('Process failed; inspect '+str(root/(arm+'.log')))
        run=Path((root/(arm+'.log')).read_text().strip().splitlines()[-1])
        records.append({'arm':arm,'run':str(run),'command':command,'summary':json.loads((run/'summary.json').read_text())})
        (root/'arms.json').write_text(json.dumps(records,indent=2)+'\n')
        print(json.dumps({'arm':arm,'run':str(run),'success':records[-1]['summary']['repair_or_first_success']}),flush=True)
    (root/'summary.json').write_text(json.dumps({'plan':str(plan_path),'stress_prerequisite':str(stress),'arms':records,
        'scope':'Selected-task hierarchical-vocabulary follow-up, not untouched generalization or weight-level learning.'},indent=2)+'\n')
    print(root,flush=True)


if __name__=='__main__':main()
