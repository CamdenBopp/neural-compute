"""Native source-reuse ceiling, never a neural cross-modal selection result."""
import argparse
from datetime import datetime,timezone
import hashlib,json,tarfile
from pathlib import Path

from executable.experiment import save
from executable.controller_transfer import sha

PRIMARY=Path('artifacts/executable/controller-transfer/pilot-1')
VISUAL=Path('artifacts/executable/controller-transfer/wording-diagnostic-1')


def native_response(source):
    from executable.prompts import extract_final
    text='```c\n'+source+'```'
    if extract_final(text)!=('c',source):raise ValueError('Cannot serialize this source without changing bytes')
    return text


def prepare(root):
    comparison=json.loads((VISUAL/'comparison.json').read_text())
    if not comparison['complete']:raise ValueError('Finish request-formulation diagnostic first')
    parent=json.loads((PRIMARY/'plan.json').read_text());jobs=[]
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    for job in parent['jobs']:
        if job['spec']['modality']!='audio':continue
        original=VISUAL/'adapted'/job['id'].replace('audio-','visual-')
        metrics=json.loads((original/'metrics.json').read_text())
        if not metrics['success']:raise ValueError('The all-eight ceiling requires every paired visual source to be verified')
        source=original/f"attempt-{metrics['attempts'][-1]['attempt']}"/'candidate.c'
        native_response(source.read_text())
        destination=root/(job['id']+'-controller.c');destination.write_bytes(source.read_bytes())
        jobs.append(job|{'controller':str(destination),'controller_sha256':sha(destination),'original_visual_trial':str(original),'original_source':str(source)})
    (root/'audio-backend.c').write_bytes((PRIMARY/'audio-instrumented.c').read_bytes())
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'jobs':jobs,'backend_sha256':sha(root/'audio-backend.c'),
          'scope':'Native cross-modal source relinking ceiling. Unchanged model-authored visual C controller, same codebook/timings/messages, explicitly supplied native-repaired audio backend. No neural generation, prompt interpretation, model routing, repair or weight update. Not a neural transfer success.',
          'policy':'Freeze all eight source hashes before scoring audio. One execution proposal per task, no editing or replacements. Same independent decoder and finish requirement as the primary cohort.'}
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(root,flush=True)


def run(root):
    from executable import experiment
    from executable.compiler_sdk import compile_program_v2
    from executable.component_policy import validate_controller
    from executable.evaluation_contract import apply
    from executable.native_repair import NativeProposer
    from executable.prompts import extract_final
    from executable.pulse_contract import DECLARATIONS
    from executable.verifiers import verify
    root=Path(root);plan=json.loads((root/'plan.json').read_text());backend=root/'audio-backend.c'
    if sha(backend)!=plan['backend_sha256']:raise ValueError('Registered backend changed')
    class Reuse(NativeProposer):
        manifest={'model':'native-source-relink','revision':'unchanged-visual-controller-v1'}
        def generate(self,*args,**kwargs):
            result=super().generate(*args,**kwargs)
            result['text']=native_response(self.variants[self.index-1]['source'])
            result['source_origin']='native-cross-modal-source-relink'
            return result
    experiment.extract=extract_final
    experiment.verify=lambda target,spec,message,execution:apply(target,verify(target,spec,message,execution),{'text_exact':'DONE'})
    rows=[]
    for job in plan['jobs']:
        source=Path(job['controller'])
        if sha(source)!=job['controller_sha256']:raise ValueError('Registered controller changed')
        candidate=source.read_text();spec=job['spec']
        def compile_candidate(body,language,target):
            if language!='c' or body!=candidate:raise ValueError('Source reuse must be byte-preserving')
            if hashlib.sha256(body.encode()).hexdigest()!=job['controller_sha256']:raise ValueError('Controller byte hash differs')
            validate_controller(body,extra_forbidden=['output_cursor','finished','NC_F0','NC_F1'])
            target=Path(target);(target/'candidate.c').write_text(body);(target/'linked-function.c').write_bytes(backend.read_bytes())
            config=f"#define NC_F0 {spec['frequencies_hz'][0]}\n#define NC_F1 {spec['frequencies_hz'][1]}\n"
            (target/'backend-config.h').write_text(config);(target/'pulse-contract.h').write_text(DECLARATIONS)
            return compile_program_v2(config+DECLARATIONS+backend.read_text()+'\n'+body,'c',target)
        experiment.compile_program=compile_candidate
        experiment.evaluation_messages=lambda *_:(job['development'],job['sealed'])
        target=root/'trials'/job['id']
        result=experiment.trial(Reuse([{'source':candidate,'original_visual_trial':job['original_visual_trial']}]),spec,target,spec['seed'],attempts=1,
            starting_messages=job['messages'],evaluation_profile='bounded-lengths',components=[{'source_origin':'native-search','backend_sha256':plan['backend_sha256'],'scope':plan['scope']}])
        result.update(source_origin='native-cross-modal-source-relink',on_policy_rl_eligible=False)
        save(target/'metrics.json',result);save(target/'evaluation-contract.json',{'text_exact':'DONE'})
        entry=experiment.retain(target,'artifacts/executable/library') if result['success'] else None
        rows.append({'job':job['id'],'success':result['success'],'source_controller_unchanged':sha(source)==job['controller_sha256'],'generated_neural_tokens':0,'library_entry':entry})
        save(root/'summary.json',{'complete':len(rows)==len(plan['jobs']),'success':sum(x['success'] for x in rows),'expected':len(plan['jobs']),'rows':rows,'scope':plan['scope']})
    print(json.dumps({'success':sum(x['success'] for x in rows),'expected':len(plan['jobs'])}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run']);parser.add_argument('--root',type=Path,required=True);args=parser.parse_args()
    prepare(args.root) if args.action=='prepare' else run(args.root)
