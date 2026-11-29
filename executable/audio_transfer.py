"""Run the prospectively registered matched audio-to-visual reference pilot."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from executable.report import summarize

ROOT=Path('artifacts/executable/subgoal-curriculum')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('curriculum_session',type=Path);args=parser.parse_args()
    plan=json.loads((ROOT/'audio-transfer-plan.json').read_text())
    steps=json.loads((args.curriculum_session/'steps.json').read_text())
    control=next(step for step in steps if step['name']=='visual-control')
    if control['status']!='completed':raise ValueError('Visual control is not complete')
    source=Path(plan['audio_reference'])
    if hashlib.sha256(source.read_bytes()).hexdigest()!=plan['audio_reference_sha256']:raise ValueError('Registered audio reference changed')
    output=ROOT/('audio-transfer-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));output.mkdir()
    records=[{'arm':'no-reference','run':control['run'],'analysis':summarize(control['run'])}]
    for name,reference in [('same-protocol-audio',plan['audio_reference']),('unrelated-dtmf',plan['unrelated_reference'])]:
        command=[sys.executable,'-m','executable.experiment','--preset',plan['preset'],'--model-manifest',plan['model_manifest'],
                 '--attempts',str(plan['attempts']),'--only','invented-visual','--seeds',str(plan['seed']),'--library-source',reference]
        with (output/(name+'.log')).open('w') as log:
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError(name+' failed as a process; inspect preserved log')
        run=Path((output/(name+'.log')).read_text().strip().splitlines()[-1])
        records.append({'arm':name,'reference_sha256':hashlib.sha256(Path(reference).read_bytes()).hexdigest(),'command':command,'run':str(run),'analysis':summarize(run)})
        (output/'arms.json').write_text(json.dumps(records,indent=2)+'\n')
        print(json.dumps({'arm':name,'run':str(run),'success':records[-1]['analysis']['repair_or_first_success']}),flush=True)
    configs=[json.loads((Path(record['run'])/'configuration.json').read_text()) for record in records]
    keys=['model_manifest','adapter','preset','seeds','only','attempts','temperature','repair_temperature','top_p','top_k','compiler_profile','task_prompt','code_extraction','document_limits','spec_examples','feedback_detail','feedback_paths','repair_context','repair_strategy']
    matched={key:all(config.get(key)==configs[0].get(key) for config in configs) for key in keys}
    if not all(matched.values()):raise ValueError('Arms are not configuration matched: '+str(matched))
    result={'plan':'artifacts/executable/subgoal-curriculum/audio-transfer-plan.json','curriculum_session':str(args.curriculum_session),
            'configuration_match':matched,'arms':records,'interpretation':'Single-seed source-library reuse pilot. References differ in length; report actual prompt/action costs. No weight-level learning or general transfer claim.'}
    (output/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(output,flush=True)


if __name__=='__main__':main()
