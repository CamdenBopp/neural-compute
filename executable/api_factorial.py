"""Execute a registered 2x2 interface study without changing the reward oracle."""
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys


def main():
    plan_path=Path('artifacts/executable/api-factorial/plan.json');plan=json.loads(plan_path.read_text())
    root=plan_path.parent/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir()
    records=[]
    for arm in plan['arms']:
        command=[sys.executable,'-m','executable.experiment','--preset',plan['preset'],'--model-manifest',plan['model_manifest'],
            '--only','invented-visual','--seeds',str(plan['task_seed']),'--generation-seed',str(plan['generation_seed']),
            '--attempts',str(plan['attempts']),'--repair-context',plan['repair_context'],'--component',plan['component']]
        if arm['clock']:command+=['--clock-api-docs']
        if arm['named']:command+=['--named-palette']
        with (root/(arm['name']+'.log')).open('w') as log:
            process=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        if process.returncode:raise RuntimeError('Stage process failed; inspect '+str(root/(arm['name']+'.log')))
        run=Path((root/(arm['name']+'.log')).read_text().strip().splitlines()[-1])
        manifest=json.loads((run/f"{plan['task_seed']}-invented-visual/evaluation_manifest.json").read_text())
        assert {key:manifest[key] for key in ['development','sealed']}==plan['evaluation_messages']
        records.append({'arm':arm,'command':command,'run':str(run),'summary':json.loads((run/'summary.json').read_text())})
        (root/'arms.json').write_text(json.dumps(records,indent=2)+'\n')
        print(json.dumps({'arm':arm['name'],'run':str(run),'success':records[-1]['summary']['repair_or_first_success']}),flush=True)
    configs=[json.loads((Path(record['run'])/'configuration.json').read_text()) for record in records]
    keys=['model_manifest','adapter','seeds','generation_seed','attempts','top_p','top_k','temperature','repair_context','compiler_profile','code_extraction','component','feedback_detail','spec_examples','document_limits','evaluation_profile']
    matched={key:all(config[key]==configs[0][key] for config in configs) for key in keys}
    result={'plan':str(plan_path),'arms':records,'matched_settings':matched,
            'scope':'Single fresh task seed. Fixed candidate budgets, different interface information and prompt-token costs. No weight changes or broad causal/generalization claim.'}
    (root/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    assert all(matched.values()),matched
    print(root,flush=True)


if __name__=='__main__':main()
