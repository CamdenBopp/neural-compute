"""Paired fixed-failure repair probes; source is supplied by the prior model."""
from datetime import datetime,timezone
import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys
import tarfile

from executable import experiment
from executable.compiler_sdk import compile_program_v2
from executable.diagnostics import observe
from executable.model import CodeModel
from executable.prompts import extract_final


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--plan',type=Path,default=Path('artifacts/executable/visual-repair/plan.json'))
    plan_path=parser.parse_args().plan
    plan=json.loads(plan_path.read_text());parent=Path(plan['parent_trial'])
    metrics=json.loads((parent/'metrics.json').read_text())
    assert not any('sealed' in record for record in metrics['attempts']), 'Parent already consumed sealed feedback'
    source=parent/f"attempt-{metrics['attempts'][-1]['attempt']}"
    assert hashlib.sha256((source/'program.c').read_bytes()).hexdigest()==plan['source_sha256']
    spec=json.loads((parent/'spec.json').read_text())
    original_chat=json.loads((source/'messages.json').read_text())
    generated=json.loads((source/'generation.json').read_text())
    feedback=json.loads(json.loads((source/'model_feedback.json').read_text())['text'])
    raw=json.loads((source/'feedback.json').read_text())
    instruction=original_chat[-1]['content'].split('\n',1)[0]
    base_config=json.loads((parent.parent/'configuration.json').read_text())
    library=Path(base_config['library_source']).read_text()
    root=Path('artifacts/executable/runs')/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir()
    config=base_config|{'initialization':'repair','parent_trial':str(parent),'attempts':plan['attempts_per_arm'],
        'feedback_detail':'trace' if 'edits' in plan['arms'] else 'paired-media-trace',
        'proposal_format':'paired-program-edits' if 'edits' in plan['arms'] else 'program',
        'format_directive_normalized':'edits' in plan['arms'],'python':platform.python_version(),'platform':platform.platform(),
        'source_sha256':{str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in Path('executable').glob('*.py')}}
    experiment.save(root/'configuration.json',config);experiment.save(root/'registered-plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
        archive.add('executable/requirements.lock',arcname='executable/requirements.lock')
    model=CodeModel(plan['model_manifest'],top_p=plan['top_p'],top_k=plan['top_k'])
    experiment.compile_program=compile_program_v2;experiment.extract=extract_final
    results=[]
    for mode in plan['arms']:
        supplied=json.loads(json.dumps(feedback))
        if mode!='media':
            for index,item in enumerate(supplied['tests']):
                case=raw['development'][index]
                observation=observe(source/f'development-{index}',spec,case['execution'],message=case['message'],contract=True)
                assert {key:value for key,value in observation.items() if key!='layout_contract'}==item['media_observations']
                item['media_observations']=observation
        current_source=(source/'program.c').read_text()
        proposal_format=mode if mode in ['program','edits'] else 'program'
        detail=mode if mode in ['media','trace'] else 'trace'
        if mode in ['program','edits']:
            if mode=='edits':
                from executable.edits import request
                content=request(current_source,json.dumps(supplied))
            else:
                content='CURRENT SOURCE:\n```c\n'+current_source+'\n```\nDEVELOPMENT FEEDBACK:\n'+json.dumps(supplied)+'\nCorrect the source. Return one complete fenced C program, without prose.'
            chat=original_chat[:2]+[{'role':'user','content':content}]
            directive='Return one complete fenced c program defining void run(void).'
            assert chat[0]['content'].count(directive)==1
            chat[0]=chat[0]|{'content':chat[0]['content'].replace(directive,'Return the repair representation requested in the current user message. The resulting C program must define void run(void).')}
        else:
            chat=original_chat[:2]+[{'role':'assistant','content':generated['text']},
                {'role':'user','content':instruction+'\n'+json.dumps(supplied)}]
        directory=root/mode
        result=experiment.trial(model,spec,directory,plan['seed'],attempts=plan['attempts_per_arm'],library=library,
            repair_strategy='diagnose',temperature=plan['temperature'],feedback_detail=detail,feedback_paths='stable',
            repair_context='last',starting_messages=chat,parent_trial=parent,proposal_format=proposal_format,starting_source=current_source)
        expected=json.loads((parent/'evaluation_manifest.json').read_text())
        actual=json.loads((directory/'evaluation_manifest.json').read_text())
        assert actual['development']==expected['development'] and actual['sealed']==expected['sealed']
        results.append(result)
        experiment.save(root/'summary.json',{'initialization':'repair','parent_trial':str(parent),'trials':len(results),
            'pass_at_one':sum(r['pass_at_one'] for r in results)/len(results),
            'repair_or_first_success':sum(r['success'] for r in results)/len(results),'results':results,
            'caution':'Conditional repair of a selected inspected failure, not fresh generation.'})
    experiment.save(root/'retained.json',[experiment.retain(root/mode,'artifacts/executable/library') for mode in plan['arms']])
    print(root,flush=True)


if __name__=='__main__':main()
