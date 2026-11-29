"""Source-only, fixed-failure repair probes with the checked acquired vocabulary."""
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
import tarfile
from executable import experiment
from executable.compiler_sdk import compile_program_v2
from executable.component_registry import load_bundle
from executable.component_policy import validate_controller
from executable.edits import request
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.pulse_contract import DECLARATIONS


def main():
    plan=json.loads(Path('artifacts/executable/coder-edits/plan.json').read_text());parent=Path(plan['parent_trial'])
    metrics=json.loads((parent/'metrics.json').read_text());assert not any('sealed' in row for row in metrics['attempts'])
    selected=parent/f"attempt-{metrics['attempts'][-1]['attempt']}";source=(selected/'candidate.c').read_text()
    assert hashlib.sha256(source.encode()).hexdigest()==plan['source_sha256']
    original=json.loads((selected/'messages.json').read_text())[:2];directive='Return one complete fenced c program defining void run(void).'
    assert original[0]['content'].count(directive)==1
    original[0]['content']=original[0]['content'].replace(directive,'Return the repair representation requested in the current user message. The resulting C program must define void run(void).')
    feedback=json.loads((selected/'model_feedback.json').read_text())['text']
    config=json.loads((parent.parent/'configuration.json').read_text());bundle=load_bundle(config['component'])
    spec=json.loads((parent/'spec.json').read_text())
    root=Path('artifacts/executable/runs')/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir()
    experiment.save(root/'configuration.json',config|{'initialization':'repair','parent_trial':str(parent),'proposal_format':'paired-program-edits',
        'generation_seed':plan['generation_seed'],'attempts':plan['attempts'],'source_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('executable').glob('*.py')}})
    experiment.save(root/'registered-plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for p in Path('executable').glob('*.py'):archive.add(p,arcname=str(p))
        archive.add('executable/requirements.lock',arcname='executable/requirements.lock')
    def compile_candidate(candidate,language,directory):
        if language!='c':raise ValueError('This repair probe requires C')
        validate_controller(candidate,extra_forbidden=['nc_signal_segment','nc_gap_segment'])
        target=Path(directory);(target/'candidate.c').write_text(candidate);(target/'linked-function.c').write_text(bundle['source']);(target/'pulse-contract.h').write_text(DECLARATIONS)
        return compile_program_v2(DECLARATIONS+bundle['source']+'\n'+candidate,'c',directory)
    experiment.compile_program=compile_candidate;experiment.extract=extract_final
    model=CodeModel(plan['model_manifest'],top_p=.8,top_k=20);results=[]
    for arm in plan['arms']:
        content=request(source,feedback) if arm=='edits' else 'CURRENT SOURCE:\n```c\n'+source+'\n```\nDEVELOPMENT FEEDBACK:\n'+feedback+'\nCorrect the source and return one complete fenced C program, without prose.'
        chat=json.loads(json.dumps(original))+[{'role':'user','content':content}]
        result=experiment.trial(model,spec,root/arm,plan['task_seed'],attempts=plan['attempts'],repair_strategy='diagnose',
            temperature=.7,feedback_detail='trace',feedback_paths='stable',repair_context='last',starting_messages=chat,parent_trial=parent,
            proposal_format=arm,starting_source=source,generation_seed=plan['generation_seed'],components=config['components'])
        results.append(result);experiment.save(root/'summary.json',{'trials':len(results),'initialization':'repair','results':results,
            'pass_at_one':sum(r['pass_at_one'] for r in results)/len(results),'repair_or_first_success':sum(r['success'] for r in results)/len(results)})
    experiment.save(root/'retained.json',[experiment.retain(root/arm,'artifacts/executable/library') for arm in plan['arms']])
    print(root,flush=True)


if __name__=='__main__':main()
