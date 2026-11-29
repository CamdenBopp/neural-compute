"""Reproducible frozen-base acquisition, repair and external-library trials."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import tarfile
import platform
import sys
import os
import uuid
from pathlib import Path

from executable.compiler import compile_program
from executable.model import CodeModel
from executable.prompts import initial, extract
from executable.runtime import execute
from executable.tasks import task, messages, evaluation_messages
from executable.verifiers import verify


def save(path,value):
    Path(path).write_text(json.dumps(value,indent=2)+'\n')


def trial(model,spec,directory,seed,attempts=3,library=None,repair_strategy="basic",temperature=0.0,repair_temperature=None,feedback_detail="none",feedback_paths="raw",repair_context="full",evaluation_profile="short",starting_messages=None,parent_trial=None,proposal_format="program",starting_source=None,generation_seed=None,components=None,target_granularity='program',evaluation_policy_id=None):
    if proposal_format not in ['program','edits']:raise ValueError('Unknown proposal format')
    if target_granularity not in ['program','function']:raise ValueError('Unknown target granularity')
    if proposal_format=='edits' and starting_source is None:raise ValueError('Literal edits require a starting source')
    if evaluation_policy_id is not None and (not isinstance(evaluation_policy_id,str) or not evaluation_policy_id.strip() or len(evaluation_policy_id)>128):
        raise ValueError('Evaluation policy ID must be a nonempty string of at most128 characters')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)
    save(directory/'spec.json',spec)
    chat=json.loads(json.dumps(starting_messages)) if starting_messages is not None else initial(spec,library)
    initial_chat=json.loads(json.dumps(chat))
    if repair_context=='restart' and proposal_format=='edits':raise ValueError('Restart search currently supports complete program proposals')
    development,sealed=evaluation_messages(spec,seed,evaluation_profile)
    save(directory/'evaluation_manifest.json',{'development':development,'sealed':sealed,'seed':seed,
         'evaluation_profile':evaluation_profile,'sealed_policy':'No held-out message or result supplied to generation or repair'})
    history=[];success=False;current_source=starting_source
    for index in range(attempts):
        attempt=directory/f'attempt-{index}';attempt.mkdir()
        save(attempt/'messages.json',chat)
        generated=model.generate(chat,seed=(seed if generation_seed is None else generation_seed)+index,max_tokens=3600,stream_path=attempt/'response.partial.txt',temperature=temperature if index==0 or repair_temperature is None else repair_temperature)
        generated['proposal_format']=proposal_format
        save(attempt/'generation.json',generated)
        chat.append({'role':'assistant','content':generated['text']})
        feedback={};compilation={};language=None;source=None
        try:
            if proposal_format=='edits':
                from executable.edits import apply_edits
                (attempt/'source-before.c').write_text(current_source)
                source,changes=apply_edits(current_source,generated['text']);language='c'
                save(attempt/'applied-edits.json',{'edits':changes,'source_before_sha256':hashlib.sha256(current_source.encode()).hexdigest(),'source_after_sha256':hashlib.sha256(source.encode()).hexdigest()})
                current_source=source
            else:language,source=extract(generated['text'])
            compilation=compile_program(source,language,attempt)
            feedback['compilation']=compilation
            if compilation['ok']:
                results=[]
                for j,message in enumerate(development):
                    target=attempt/f'development-{j}'
                    result=execute(attempt/'program.wasm',message,target,seed=seed)
                    verdict=verify(target,spec,message,result)
                    save(target/'verification.json',verdict)
                    observation=None
                    if feedback_detail in ['media','trace']:
                        from executable.diagnostics import observe
                        observation=observe(target,spec,result,message=message,contract=feedback_detail=='trace');save(target/'media_observations.json',observation)
                    results.append({'message':message,'execution':result,'verification':verdict,'media_observations':observation})
                feedback['development']=results
        except Exception as error:
            feedback['error']=str(error)
        dev_pass=bool(feedback.get('development')) and all(x['verification']['passed'] for x in feedback['development'])
        record={'attempt':index,'development_passed':dev_pass,'generated_tokens':generated['generated_tokens'],
                'generation_seconds':generated['seconds'],'wasm_bytes':compilation.get('wasm_bytes'),
                'feedback':feedback}
        if dev_pass:
            tests=[]
            for j,message in enumerate(sealed):
                target=attempt/f'sealed-{j}'
                result=execute(attempt/'program.wasm',message,target,seed=seed)
                verdict=verify(target,spec,message,result);save(target/'verification.json',verdict)
                tests.append({'message':message,'execution':result,'verification':verdict})
            record['sealed']=tests
            success=all(x['verification']['passed'] for x in tests)
            # Stop on first development success even if sealed fails: no oracle retry.
            history.append(record);save(attempt/'feedback.json',feedback)
            break
        save(attempt/'feedback.json',feedback)
        history.append(record)
        # Numerical evidence is retained on disk; summarize feedback within context budget.
        concise={'compilation_ok':compilation.get('ok',False),'diagnostics':compilation.get('diagnostics',''),
                 'error':feedback.get('error',compilation.get('error')),
                 'tests':[{'message':x['message'],'error':x['verification'].get('error'),
                           'decoded':x['verification'].get('decoded'),'media_observations':x.get('media_observations'),'execution_error':x['execution'].get('error')}
                          for x in feedback.get('development',[])]}
        if evaluation_profile=='bounded-lengths':
            for item,observation in zip(concise['tests'],feedback.get('development',[])):
                actual=observation['verification'].get('decoded');expected=observation['message']
                if actual is not None:
                    item['decoded_length']=len(actual)
                    item['first_mismatch_label_index']=next((i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b),None if actual==expected else min(len(actual),len(expected)))
                item['message_length']=len(expected)
                if len(expected)>128:item['message']=expected[:64]+'... [remaining input omitted from repair context; program must handle the entire stated input length]'
                if actual is not None and len(actual)>128:item['decoded']=actual[:64]+'... [remaining decoded output omitted]'
        repair_instruction='Repair the full program using this development feedback. Return a complete fenced program.'
        if repair_strategy=='diagnose':
            repair_instruction='Inspect the previous source and the execution feedback. First give a brief diagnosis of the concrete coding error, identifying the relevant expression or loop. Check that your proposed correction addresses the observed failure. Then return one complete corrected fenced C program. Preserve the public specification; do not merely change warnings or repeat the previous program.'
        feedback_text=json.dumps(concise)
        if feedback_paths=='stable':
            feedback_text=feedback_text.replace(str(attempt.resolve()),'<candidate>').replace(str(Path.cwd()),'<project>')
        save(attempt/'model_feedback.json',{'text':feedback_text,'normalization':feedback_paths})
        if repair_context=='restart':
            chat=json.loads(json.dumps(initial_chat))
        elif proposal_format=='edits':
            from executable.edits import request
            chat=chat[:2]+[{'role':'user','content':request(current_source,feedback_text)}]
        else:
            if repair_context=='last':chat=chat[:2]+[chat[-1]]
            chat.append({'role':'user','content':repair_instruction+'\n'+feedback_text})
    result={'seed':seed,'kind':spec['kind'],'modality':spec['modality'],'library_access':bool(library) or bool(components),'evaluation_profile':evaluation_profile,
            'initialization':('repair' if parent_trial is not None or proposal_format=='edits' else 'contextual' if any(message.get('role')=='assistant' for message in initial_chat) else 'fresh'),
            'prompt_source':'provided' if starting_messages is not None else 'constructed',
            'evaluation_policy_id':evaluation_policy_id,'parent_trial':str(parent_trial) if parent_trial else None,
            'proposal_format':proposal_format,
            'target_granularity':target_granularity,
            'generation_seed':generation_seed if generation_seed is not None else seed,
            'components':components or [],
            'feedback_detail':feedback_detail,'feedback_paths':feedback_paths,'repair_context':repair_context,'repair_strategy':repair_strategy,'temperature':temperature,'repair_temperature':repair_temperature,'adapter':model.adapter,'model_revision':model.manifest['revision'],'model_id':model.manifest.get('id',model.manifest.get('model')),'success':success,
            'pass_at_one':success and len(history)==1,'attempts':history,
            'total_generated_tokens':sum(x['generated_tokens'] for x in history)}
    save(directory/'metrics.json',result)
    print(json.dumps({'trial':str(directory),'success':success,'attempts':len(history)}),flush=True)
    return result


def atomic_library_bytes(path,payload):
    path=Path(path);temporary=path.with_name('.'+path.name+'.publishing-'+uuid.uuid4().hex)
    try:
        with temporary.open('xb') as stream:
            stream.write(payload);stream.flush();os.fsync(stream.fileno())
        if temporary.read_bytes()!=payload:raise ValueError('Library metadata copy failed verification')
        os.replace(temporary,path)
    finally:
        if temporary.exists():temporary.unlink()


def atomic_library_copy(source,path):
    from executable.artifact_clones import clone,copy_logical_metadata
    source=Path(source);path=Path(path);payload=source.read_bytes()
    temporary=path.with_name('.'+path.name+'.publishing-'+uuid.uuid4().hex)
    try:
        try:clone(source,temporary)
        except (OSError,AttributeError):
            if temporary.exists():temporary.unlink()
            with temporary.open('xb') as stream:
                stream.write(payload);stream.flush();os.fsync(stream.fileno())
            copy_logical_metadata(source,temporary)
        if temporary.read_bytes()!=payload:raise ValueError('Library artifact copy failed verification')
        os.replace(temporary,path)
    finally:
        if temporary.exists():temporary.unlink()


def retain(directory,library_root):
    """Publish only after all baseline trials; external memory is not weight learning."""
    directory=Path(directory);metrics=json.loads((directory/'metrics.json').read_text())
    if metrics.get('target_granularity','program')!='program':return None
    if not metrics['success']:return None
    index=metrics['attempts'][-1]['attempt'];source_dir=directory/f'attempt-{index}'
    module=(source_dir/'program.wasm').read_bytes();digest=hashlib.sha256(module).hexdigest()
    destination=Path(library_root)/digest
    provenance={'sha256':digest,'trial':str(directory.resolve()),'metrics':metrics,
                'spec':json.loads((directory/'spec.json').read_text()),'learning_type':'external_library_only'}
    contract_path=directory/'evaluation-contract.json'
    if contract_path.exists():
        from executable.evaluation_contract import apply
        contract=json.loads(contract_path.read_text())
        # Refuse unsupported metadata even when there is no replay yet.
        apply(source_dir,{'passed':False},contract)
        observations=[(f'development-{i}',item) for i,item in enumerate(metrics['attempts'][-1]['feedback'].get('development',[]))]
        observations += [(f'sealed-{i}',item) for i,item in enumerate(metrics['attempts'][-1].get('sealed',[]))]
        if not observations or not all(apply(source_dir/name,item['verification'],contract)['passed'] for name,item in observations):
            raise ValueError('Additional contract was not satisfied by the recorded acceptance outputs')
        provenance['evaluation_contract']=contract
    destination.mkdir(parents=True,exist_ok=True)
    # Keep the first canonical acquisition; additional identical binaries have
    # separate provenance observations, never silently replace the first source.
    canonical=destination/'provenance.json'
    if canonical.exists():
        first=json.loads(canonical.read_text())
        if first['sha256']!=digest or not first['metrics']['success']:
            raise ValueError('Existing canonical acquisition is invalid; inspect without overwriting')
    else:
        for name in ['program.c','candidate.c','linked-function.c','pulse-contract.h','palette-interface.h','backend-config.h','protocol-data.c','program.wat','program.s','program.ll','program.o','program.wasm','device_abi.h','compilation.json']:
            source=source_dir/name;target=destination/name
            if not source.exists():continue
            if target.exists():
                if target.read_bytes()!=source.read_bytes():
                    raise ValueError('Uncommitted library artifact differs from this acquisition; inspect preserved files')
            else:atomic_library_copy(source,target)
    if hashlib.sha256((destination/'program.wasm').read_bytes()).hexdigest()!=digest:
        raise ValueError('Library executable copy does not match its canonical identity')
    payload=(json.dumps(provenance,indent=2)+'\n').encode()
    if not canonical.exists():atomic_library_bytes(canonical,payload)
    observations=destination/'observations';observations.mkdir(exist_ok=True)
    observation=observations/(hashlib.sha256(str(directory.resolve()).encode()).hexdigest()+'.json')
    if observation.exists() and observation.read_bytes()!=payload:
        observation=observation.with_name(observation.stem+'-'+hashlib.sha256(payload).hexdigest()+'.json')
    if not observation.exists():
        if canonical.read_bytes()==payload:atomic_library_copy(canonical,observation)
        else:atomic_library_bytes(observation,payload)
    return str(destination)


def main():
    global compile_program, initial, extract
    parser=argparse.ArgumentParser()
    parser.add_argument('--preset',choices=['legacy','v0.1'],default='legacy')
    parser.add_argument('--generation-seed',type=int)
    parser.add_argument('--component',type=Path)
    parser.add_argument('--clock-api-docs',action='store_true')
    parser.add_argument('--named-palette',action='store_true')
    parser.add_argument('--component-only-output',action='store_true')
    parser.add_argument('--pulse-contract',choices=['legacy','documented','checked'],default='legacy')
    parser.add_argument('--pulse-subgoals',action='store_true')
    parser.add_argument('--evaluation-profile',choices=['short','bounded-lengths'],default='short')
    parser.add_argument('--spec-examples',action=argparse.BooleanOptionalAction,default=False)
    parser.add_argument('--code-extraction',choices=['strict','final'],default='strict')
    parser.add_argument('--document-limits',action=argparse.BooleanOptionalAction,default=False)
    parser.add_argument('--feedback-detail',choices=['none','media','trace'],default='none')
    parser.add_argument('--feedback-paths',choices=['raw','stable'],default='raw')
    parser.add_argument('--repair-context',choices=['full','last','restart'],default='full')
    parser.add_argument('--top-p',type=float,default=1.0)
    parser.add_argument('--top-k',type=int,default=0)
    parser.add_argument('--temperature',type=float,default=0.0)
    parser.add_argument('--repair-temperature',type=float)
    parser.add_argument('--task-prompt',choices=['json','verbal','contract'],default='json')
    parser.add_argument('--repair-strategy',choices=['basic','diagnose'],default='basic')
    parser.add_argument('--compiler-profile',choices=['freestanding','standard-c-sdk','standard-c-sdk-v2'],default='freestanding')
    parser.add_argument('--seeds',nargs='+',type=int,default=[11,22,33])
    parser.add_argument('--model-manifest',default='artifacts/executable/model.json')
    parser.add_argument('--attempts',type=int,default=3)
    parser.add_argument('--adapter')
    parser.add_argument('--only',choices=['dtmf','morse','invented-audio','invented-visual','invented-text'])
    parser.add_argument('--library-source',type=Path)
    args=parser.parse_args()
    if args.preset=='v0.1':
        settings={'compiler_profile':'standard-c-sdk-v2','model_manifest':'artifacts/executable/model-qwen3-4b.json','task_prompt':'contract','repair_strategy':'diagnose','temperature':.7,'top_p':.8,'top_k':20,'attempts':5,'code_extraction':'final','document_limits':True,'feedback_detail':'media','feedback_paths':'stable','repair_context':'last','spec_examples':True}
        supplied={item.split('=')[0] for item in sys.argv[1:] if item.startswith('--')}
        for key,value in settings.items():
            option=key.replace('_','-')
            if '--'+option not in supplied and '--no-'+option not in supplied:setattr(args,key,value)
    if args.attempts<1:parser.error('attempts must be positive')
    if args.named_palette and not args.component:parser.error('--named-palette requires a linked component')
    if args.component_only_output and not args.component:parser.error('--component-only-output requires a linked component')
    if args.pulse_contract!='legacy' and not args.component:parser.error('--pulse-contract requires a linked pulse component')
    if args.pulse_subgoals and not args.component:parser.error('--pulse-subgoals requires a pulse component')
    if args.clock_api_docs and args.compiler_profile!='standard-c-sdk-v2':parser.error('--clock-api-docs requires standard-c-sdk-v2')
    if args.evaluation_profile=='bounded-lengths' and (args.only is None or not args.only.startswith('invented-')):
        parser.error('bounded-lengths requires --only invented-text, invented-audio or invented-visual')
    if args.code_extraction=='final':
        from executable.prompts import extract_final as extract
    if args.compiler_profile in ['standard-c-sdk','standard-c-sdk-v2']:
        from executable.compiler_sdk import compile_program, initial
    if args.task_prompt=='contract':
        if args.compiler_profile not in ['standard-c-sdk','standard-c-sdk-v2']:raise ValueError('The contract prompt documents the standard-C SDK')
        from executable.contracts import initial
    if args.task_prompt=='verbal':
        from executable.prompts import describe
        original_initial=initial
        def initial(spec,library=None):
            chat=original_initial(spec,library)
            chat[1]['content']=describe(spec)+'\n\n'+chat[1]['content']
            return chat
    if args.compiler_profile=='standard-c-sdk-v2':
        from executable.compiler_sdk import compile_program_v2 as compile_program
        sdk_initial=initial
        def initial(spec,library=None):
            chat=sdk_initial(spec,library)
            chat[0]['content']+='\nThe standard numerical C headers are automatically included by the compiler; their functions and constants are already declared.'
            return chat
    if args.document_limits:
        limits_initial=initial
        def initial(spec,library=None):
            chat=limits_initial(spec,library)
            chat[0]['content']+='\nHard limits: 8 MiB maximum linear memory; 2 MiB initial memory; 1 MiB C stack (large local arrays can overflow it; use bounded buffers); 512 KiB Wasm call stack; 160000 PCM samples; 4 MiB total output; 512 frames; 256x256 dimensions; timestamps <=15000 ms; 30 million Wasmtime fuel and 8 seconds worker time. Do not allocate huge local arrays for hypothetical long inputs.'
            return chat
    if args.spec_examples:
        example_initial=initial
        def initial(spec,library=None):
            from executable.spec_examples import examples
            chat=example_initial(spec,library)
            worked=examples(spec)
            if worked:chat[1]['content']+='\nWORKED SYMBOLIC SPECIFICATION EXAMPLES:\n'+json.dumps(worked,indent=2)
            return chat
    components=[]
    if args.component:
        if args.compiler_profile!='standard-c-sdk-v2' or args.only!='invented-visual':
            parser.error('This component pilot requires standard-c-sdk-v2 and --only invented-visual')
        from executable.component_registry import load_bundle
        bundle=load_bundle(args.component)
        component_source=bundle['source'];digest=bundle['nodes'][-1]['sha256']
        observations=bundle['nodes'][-1]['observations'];component=bundle['root']
        if args.component_only_output and component['contract'].get('operation') not in ['segment-functions','pulse-functions']:
            parser.error('The constrained output pilot requires segment or pulse functions')
        pulse_interface=component['contract'].get('operation')=='pulse-functions'
        if args.pulse_contract!='legacy' and not pulse_interface:parser.error('--pulse-contract requires pulse functions')
        if args.pulse_subgoals and not pulse_interface:parser.error('--pulse-subgoals requires pulse functions')
        components=[{'sha256':digest,'entry':str(args.component),'contract':component['contract'],'signature':component['signature'],'scope':component['scope'],
                     'bundle_sources':[{'entry':node['entry'],'sha256':node['sha256']} for node in bundle['nodes']],
                     'output_interface':('pulse-only' if pulse_interface else 'segment-only') if args.component_only_output else 'available-component','pulse_contract':args.pulse_contract}]
        base_initial=initial
        def initial(spec,library=None):
            chat=base_initial(spec,library)
            if component['contract']['frame_size']!=[spec['frame_width'],spec['frame_height']] or [component['contract'][f'kind_{kind}_rgba'] for kind in range(3)]!=spec['colors_rgba']+[spec['silence_rgba']]:
                raise ValueError('Component contract does not match the task palette/dimensions')
            chat[0]['content']+='\nA previously model-authored function is already linked into this module: '+component['signature']+'. Its tested contract is '+json.dumps(component['contract'])+'. You may CALL this function; do not define or copy it. It fills and emits the entire framebuffer, so no pixel array is needed to call it. Its body was independently tested; it is not a host device or pretrained media model.'
            chat[1]['content']=chat[1]['content'].replace('Write the entire implementation yourself.','Write the control logic using the documented devices and permitted linked function.')
            if args.pulse_contract!='legacy':
                from executable.pulse_contract import DOMAIN_DOC
                chat[0]['content']+='\nAcquired function parameter domain: '+DOMAIN_DOC
            if args.pulse_subgoals:
                from executable.pulse_subgoals import describe
                chat[1]['content']+='\nSUPPLIED EXECUTION SUBGOALS:\n'+json.dumps(describe(spec),indent=2)
            if args.component_only_output:
                import re
                chat[0]['content']='\n'.join(line for line in chat[0]['content'].splitlines() if not re.search(r'\bemit_frame\s*\(',line))
                permitted='nc_bit_pulse or nc_finish_sequence' if pulse_interface else 'nc_signal_segment or nc_gap_segment'
                chat[0]['content']+='\nFor this constrained-composition condition, all frame output must use '+permitted+'. Do not reference raw emit_frame, emit_frame_for_bit, emit_pcm or emit_text'+(', nc_signal_segment or nc_gap_segment' if pulse_interface else '')+'. The compiler rejects those identifiers in candidate source. Use the documented RETURN value to manage caller time; these functions do not modify caller variables automatically.'
                chat[1]['content']=chat[1]['content'].replace('emit_frame(buffer,width,height,timestamp_ms) copies an RGBA byte buffer.','Use the permitted segment functions to emit frames.')
            return chat
        base_compile=compile_program
        def compile_program(source,language,directory):
            if language!='c':raise ValueError('The linked component pilot requires C')
            if args.component_only_output:
                from executable.component_policy import validate_controller
                validate_controller(source,extra_forbidden=['nc_signal_segment','nc_gap_segment'] if pulse_interface else [])
            target=Path(directory);(target/'candidate.c').write_text(source);(target/'linked-function.c').write_text(component_source)
            from executable.api_variants import PALETTE_DECLARATIONS
            declarations=PALETTE_DECLARATIONS if args.named_palette else ''
            if declarations:(target/'palette-interface.h').write_text(declarations)
            if args.pulse_contract=='checked':
                from executable.pulse_contract import DECLARATIONS
                (target/'pulse-contract.h').write_text(DECLARATIONS)
                declarations+=DECLARATIONS
            result=base_compile(declarations+component_source+'\n\n'+source,language,directory)
            result['linked_components']=components
            save(target/'compilation.json',result)
            return result
    if args.clock_api_docs or args.named_palette:
        api_initial=initial
        def initial(spec,library=None):
            from executable.api_variants import augment_chat
            return augment_chat(api_initial(spec,library),args.clock_api_docs,args.named_palette)
    root=Path('artifacts/executable/runs')/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True)
    config=vars(args)|{'component':str(args.component) if args.component else None,'components':components,'library_source':str(args.library_source) if args.library_source else None, 'python':platform.python_version(), 'platform':platform.platform(), 'source_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('executable').glob('*.py')}}
    save(root/'configuration.json',config)
    if components:
        (root/'linked-function.c').write_text(component_source);save(root/'component-observations.json',observations)
        fragments=root/'component-sources';fragments.mkdir()
        for node in bundle['nodes']:(fragments/(node['sha256']+'.c')).write_text(node['source'])
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
        archive.add('executable/requirements.lock',arcname='executable/requirements.lock')
    model=CodeModel(manifest=args.model_manifest,adapter=args.adapter,top_p=args.top_p,top_k=args.top_k);results=[];directories=[]
    for seed in args.seeds:
        names=[args.only] if args.only else ['dtmf','morse','invented-audio','invented-visual']
        for name in names:
            if args.only and name!=args.only:continue
            spec=task('invented',seed,name.split('-')[1]) if name.startswith('invented') else task(name,seed)
            directory=root/f'{seed}-{name}'
            result=trial(model,spec,directory,seed,args.attempts,args.library_source.read_text() if args.library_source else None,args.repair_strategy,args.temperature,args.repair_temperature,args.feedback_detail,args.feedback_paths,args.repair_context,args.evaluation_profile,generation_seed=args.generation_seed,components=components)
            results.append(result);directories.append(directory)
            save(root/'summary.json',{'trials':len(results),'pass_at_one':sum(x['pass_at_one'] for x in results)/len(results),
                'repair_or_first_success':sum(x['success'] for x in results)/len(results),'results':results})
    # No baseline task had access to any earlier successful trial.
    entries=[retain(d,'artifacts/executable/library') for d in directories]
    save(root/'retained.json',entries)
    print(str(root),flush=True)

if __name__=='__main__':main()
