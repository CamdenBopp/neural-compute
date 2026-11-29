"""Morse controller acquisition with a disclosed provided native audio backend."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import tarfile

from executable.controller_transfer import AUDIO,MODEL,instrument_finish,prompt as controller_prompt,sha
from executable.experiment import save


def public_lookup_data(codebook):
    """Bind the supplied protocol dictionary as C data, without an encoder."""
    rows=[]
    for key,value in sorted(codebook.items()):
        if len(key)!=1 or not 0<=ord(key)<128 or not value or set(value)-{'.','-'}:
            raise ValueError('Expected ASCII labels and nonempty dot/dash strings')
        rows.append(f'[{ord(key)}]={json.dumps(value)}')
    return 'static const char *const nc_morse_codes[128] = {'+','.join(rows)+'};\n'


def prompt(spec):
    from executable.contracts import initial
    from executable.tasks import task
    system=controller_prompt(task('invented',1,'audio'))[0]['content']
    request=initial(spec)[1]['content'].replace('Write the entire implementation yourself.','Write the controller using the supplied functions.')
    request=request.replace('emit_pcm(buffer,count,8000) appends float32 PCM in [-1,1].','')
    request+='\nAll output uses the linked pulse API. In this backend encoded_bit=0 selects the required 623-Hz tone; encoded_bit=1 selects an unrelated 1421-Hz tone. signal_ms and gap_ms specify actual mark and following silence durations; both must be positive. The backend generates the PCM and checks the consecutive cursor. Finish closes the sequence and emits no additional audio. Implement input handling, Morse mapping, mark timing and replacement gap selection in your controller. Do not generate raw audio or redefine the linked functions.\n'
    return [{'role':'system','content':system},{'role':'user','content':request}]


def prepare(root,model_manifest=MODEL,seeds=(6201,6202,6203)):
    from executable.tasks import task,evaluation_messages
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    jobs=[]
    for index,seed in enumerate(seeds):
        spec=task('morse',seed);dev,sealed=evaluation_messages(spec,seed)
        jobs.append({'id':str(seed),'spec':spec,'messages':prompt(spec),'development':dev,'sealed':sealed,'generation_seed':102001+index*10})
    (root/'original-backend.c').write_bytes(AUDIO.read_bytes())
    (root/'instrumented-backend.c').write_text(instrument_finish(AUDIO.read_text()))
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'model_manifest':str(model_manifest),'model_manifest_sha256':sha(model_manifest),
          'backend_source':str(AUDIO),'backend_sha256':sha(AUDIO),'instrumented_sha256':sha(root/'instrumented-backend.c'),
          'jobs':jobs,'attempts':3,'temperature':.7,'top_p':.8,'top_k':20,
          'scope':'Frozen pretrained controller with supplied native-repaired sine/silence backend. No adaptation or retrieval. Familiar Morse is likely pretraining recall, not a novel algorithm. Not raw PCM synthesis or neural helper acquisition. Generation seeds are samples, not independent algorithm definitions. Different pretrained models do not isolate parameter count or architecture.',
          'acceptance':'Existing independent Morse media decoder plus exactly one trusted finish marker. Development feedback only; first development success gets sealed once and then stops. No sealed repair.',
          'stress_policy':'Any success requires separate fresh punctuation, lowercase, whitespace and long-input checks before broad input-class claims.'}
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for p in Path('executable').glob('*.py'):archive.add(p,arcname=str(p))
    print(root,flush=True)


def run(root):
    from executable import experiment
    from executable.compiler_sdk import compile_program_v2
    from executable.component_policy import validate_controller
    from executable.model import CodeModel
    from executable.prompts import extract_final
    from executable.pulse_contract import DECLARATIONS
    from executable.verifiers import verify
    root=Path(root);plan=json.loads((root/'plan.json').read_text())
    if sha(plan['model_manifest'])!=plan['model_manifest_sha256'] or sha(root/'instrumented-backend.c')!=plan['instrumented_sha256']:raise ValueError('Registered source or manifest changed')
    if plan.get('adapter') and sha(Path(plan['adapter'])/'adapters.safetensors')!=plan['adapter_sha256']:raise ValueError('Registered adapter changed')
    backend=(root/'instrumented-backend.c').read_text()
    data=''
    if plan.get('provided_data'):
        path=root/plan['provided_data']['file']
        if sha(path)!=plan['provided_data']['sha256']:raise ValueError('Registered public data changed')
        data=path.read_text()
    def compile_candidate(source,language,target):
        if language!='c':raise ValueError('Controller condition requires C')
        validate_controller(source,extra_forbidden=['output_cursor','finished','NC_F0','NC_F1',*plan.get('internal_symbols',[])])
        if re.search(r'\b(?:nc_bit_pulse|nc_finish_sequence)\s*\([^;{}]*\)\s*\{',source):raise ValueError('Do not redefine linked functions')
        target=Path(target);(target/'candidate.c').write_text(source);(target/'linked-function.c').write_text(backend)
        config='#define NC_F0 623\n#define NC_F1 1421\n';(target/'backend-config.h').write_text(config);(target/'pulse-contract.h').write_text(DECLARATIONS)
        if data:(target/'protocol-data.c').write_text(data)
        return compile_program_v2(config+DECLARATIONS+backend+'\n'+data+source,'c',target)
    def checked_verify(target,spec,message,execution):
        verdict=verify(target,spec,message,execution)
        marker=(Path(target)/'text.txt').read_text() if (Path(target)/'text.txt').exists() else None
        verdict['completion_marker_passed']=marker=='DONE'
        if marker!='DONE':verdict.update(passed=False,error='Expected exactly one observed finish call; '+str(verdict.get('error','')))
        return verdict
    experiment.compile_program=compile_candidate;experiment.extract=extract_final;experiment.verify=checked_verify
    model=CodeModel(plan['model_manifest'],adapter=plan.get('adapter'),top_p=plan['top_p'],top_k=plan['top_k']);results=[]
    for job in plan['jobs']:
        experiment.evaluation_messages=lambda *_:(job['development'],job['sealed'])
        initial_source=None
        if job.get('initial_controller'):
            if sha(job['initial_controller'])!=job['initial_controller_sha256']:raise ValueError('Frozen initial controller changed')
            initial_source=Path(job['initial_controller']).read_text()
        result=experiment.trial(model,job['spec'],root/'trials'/job['id'],job['spec']['seed'],attempts=plan['attempts'],
            temperature=plan['temperature'],starting_messages=job['messages'],generation_seed=job['generation_seed'],
            starting_source=initial_source,proposal_format=plan.get('proposal_format','program'),
            repair_context=plan.get('repair_context','full'),parent_trial=plan.get('repair_parent'),
            feedback_detail=plan.get('feedback_detail','none'),
            repair_strategy=plan.get('repair_strategy','basic'),
            evaluation_policy_id=plan.get('evaluation_policy_id'),
            components=[{'source_origin':'native-search','source_sha256':plan['backend_sha256'],'scope':plan['scope']},
                        *([{'source_origin':'public-constant-binding',**plan['provided_data']}] if data else [])])
        results.append({'job':job['id'],'success':result['success'],'pass_at_one':result['pass_at_one'],'attempts':len(result['attempts'])})
        save(root/'summary.json',{'completed':len(results),'expected':len(plan['jobs']),'success':sum(r['success'] for r in results),'results':results,'scope':plan['scope']})


def prepare_edits(root):
    from executable.edits import request
    parent=Path('artifacts/executable/morse-controller/code-model-control-1');plan=json.loads((parent/'plan.json').read_text())
    status=json.loads((parent/'summary.json').read_text())
    if status['completed']!=1 or status['success']!=0:raise ValueError('This diagnostic requires the completed failed code-model control')
    root=Path(root);root.mkdir(parents=True,exist_ok=False);job=plan['jobs'][0];original=parent/'trials'/job['id']/'attempt-0'
    source=original/'candidate.c';initial=root/'initial-controller.c';initial.write_bytes(source.read_bytes())
    messages=json.loads(json.dumps(job['messages']))
    old='Return one complete fenced c program.'
    if messages[0]['content'].count(old)!=1:raise ValueError('Expected unique original response-format instruction')
    messages[0]['content']=messages[0]['content'].replace(old,'Return a complete fenced C program for initial proposals. For literal-edit repair requests, return only the requested fenced JSON object of edits.')
    generation=json.loads((original/'generation.json').read_text());feedback=json.loads((original/'model_feedback.json').read_text())['text']
    messages += [{'role':'assistant','content':generation['text']},{'role':'user','content':request(initial.read_text(),feedback)}]
    updated=job|{'messages':messages,'generation_seed':job['generation_seed']+1,'initial_controller':str(initial),'initial_controller_sha256':sha(initial)}
    (root/'instrumented-backend.c').write_bytes((parent/'instrumented-backend.c').read_bytes())
    (root/'original-backend.c').write_bytes((parent/'original-backend.c').read_bytes())
    plan.update(jobs=[updated],registered_utc=datetime.now(timezone.utc).isoformat(),attempts=2,proposal_format='edits',repair_context='last',repair_parent=str(original.parent),
                scope='Focused literal-edit repair of the frozen failed 7B Morse proposal. Two repair queries, matched to the original full-regeneration repair count, generation seeds, sampler, public task, backend and acceptance messages. No human source changes or suggested fixes. Response representation and subsequent context management differ; input-token cost is not matched. Reused task is a post-hoc diagnostic, not fresh generalization.',
                original_source=str(source),original_source_sha256=sha(source),initial_proposal_tokens=generation['generated_tokens'])
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(root,flush=True)


def prepare_data(root):
    parent=Path('artifacts/executable/morse-controller/code-model-control-1')
    plan=json.loads((parent/'plan.json').read_text());root=Path(root);root.mkdir(parents=True,exist_ok=False)
    job=plan['jobs'][0];data=public_lookup_data(job['spec']['codebook'])
    (root/'protocol-data.c').write_text(data)
    addition='\nAdditional public data binding: the compiler already supplies static const char *const nc_morse_codes[128]. Index it by an unsigned ASCII character code. Each supported uppercase character indexes its exact dot/dash string from the public codebook; unsupported entries are NULL. Do not redeclare or redefine it. This table contains only protocol data, not input normalization, timing, gap planning, pulse generation or an encoder. Implement those control decisions yourself.\n'
    job['messages'][0]['content']+=addition
    for name in ['original-backend.c','instrumented-backend.c','stress-plan.json']:
        (root/name).write_bytes((parent/name).read_bytes())
    plan.update(registered_utc=datetime.now(timezone.utc).isoformat(),parent=str(parent),
                provided_data={'file':'protocol-data.c','sha256':sha(root/'protocol-data.c'),'meaning':'Exact public Morse dictionary as an ASCII-indexed C array; all algorithmic control remains model-generated.'},
                scope='Public-data representation assistance on the matched failed 7B Morse task. Same JSON specification remains in the request, plus a compiled read-only C lookup array and its declaration. No encoder, repair hints or teacher program. Same model, sampler, seeds, three-query budget, backend and acceptance messages. Reused task is a post-hoc diagnostic, not untouched generalization.')
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(root,flush=True)


def prepare_state(root):
    from executable.contract_observer import instrument,remove,INTERNAL_SYMBOLS,DESCRIPTION
    from executable.compiler_sdk import compile_program_v2
    from executable.pulse_contract import DECLARATIONS
    from executable.runtime import execute
    from executable.diagnostics import observe
    parent=Path('artifacts/executable/morse-controller/public-data-1');plan=json.loads((parent/'plan.json').read_text())
    status=json.loads((parent/'summary.json').read_text())
    if status['completed']!=1 or status['success']!=0:raise ValueError('Requires completed failed public-data condition')
    root=Path(root);root.mkdir(parents=True,exist_ok=False);job=plan['jobs'][0]
    original=(parent/'instrumented-backend.c').read_text();wrapped=instrument(original)
    if remove(wrapped)!=original:raise ValueError('Observer changed original backend body')
    (root/'instrumented-backend.c').write_text(wrapped)
    for name in ['original-backend.c','protocol-data.c','stress-plan.json']:(root/name).write_bytes((parent/name).read_bytes())
    initial=parent/'trials'/job['id']/'attempt-0';source=(initial/'candidate.c').read_text()
    save(root/'instrumentation-plan.json',{'parent':str(parent),'initial_source_sha256':sha(initial/'candidate.c'),
         'original_backend_sha256':sha(parent/'instrumented-backend.c'),'observed_backend_sha256':sha(root/'instrumented-backend.c'),
         'scope':'Log rejected arguments and existing state immediately before the unchanged backend rejects them. Valid calls emit no diagnostic text. No decoder changes or source correction. Probe only the two development messages; no sealed execution.'})
    probe=root/'probe';probe.mkdir()
    data=(root/'protocol-data.c').read_text();config='#define NC_F0 623\n#define NC_F1 1421\n'
    compiled=compile_program_v2(config+DECLARATIONS+wrapped+'\n'+data+source,'c',probe)
    if not compiled['ok']:raise ValueError('Observer probe did not compile')
    observations=[]
    for index,message in enumerate(job['development']):
        target=probe/f'development-{index}';execution=execute(probe/'program.wasm',message,target)
        previous=initial/f'development-{index}'
        if execution['ok'] or (target/'audio.f32').read_bytes()!=(previous/'audio.f32').read_bytes():
            raise ValueError('Observer changed the known rejected program or its PCM prefix')
        observations.append({'message':message,'observation':observe(target,job['spec'],execution,message,True)})
    save(root/'probe-observations.json',observations)
    messages=json.loads((parent/'trials'/job['id']/'attempt-1/messages.json').read_text())
    messages[-1]['content']+='\nADDITIONAL OBSERVED EXECUTION DATA:\n'+DESCRIPTION+'\n'+json.dumps(observations)
    job.update(messages=messages,generation_seed=job['generation_seed']+1)
    plan.update(registered_utc=datetime.now(timezone.utc).isoformat(),parent=str(parent),attempts=6,feedback_detail='trace',
                internal_symbols=INTERNAL_SYMBOLS,instrumented_sha256=sha(root/'instrumented-backend.c'),repair_parent=str(initial.parent),
                inherited_initial_tokens=json.loads((initial/'generation.json').read_text())['generated_tokens'],
                scope='Post-hoc factual state-feedback repair of the frozen failed public-data proposal. First two repair queries match the original remaining repair budget and seeds; four additional queries form an explicitly larger engineering budget. Same weights, sampler, task, media decoder and finish acceptance. Failure-only guest instrumentation reports actual arguments/state and preserves the original backend body and PCM prefix. No suggested source fixes, target waveform or sealed feedback.')
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(root,flush=True)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','prepare-edits','prepare-data','prepare-state','run']);parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--model-manifest',type=Path,default=MODEL);parser.add_argument('--seeds',type=int,nargs='+',default=[6201,6202,6203]);args=parser.parse_args()
    if args.action=='prepare':prepare(args.root,args.model_manifest,args.seeds)
    elif args.action=='prepare-edits':prepare_edits(args.root)
    elif args.action=='prepare-data':prepare_data(args.root)
    elif args.action=='prepare-state':prepare_state(args.root)
    else:run(args.root)


if __name__=='__main__':main()
