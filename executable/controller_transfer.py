"""Paired controller transfer with supplied, provenance-separated media backends."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import tarfile

from executable.experiment import save

VISUAL=Path('artifacts/executable/components/ec3dd8f7828bb1ae644722338d564025495931ceb81b6439c906ea2a102917ce')
AUDIO=Path('artifacts/executable/audio-register-repair/20261124T194636292505Z/backend-function.c')
ADAPTER=Path('artifacts/executable/repair-distillation/template-control-1/adapter')
MODEL=Path('artifacts/executable/model-qwen3-4b-upstream-template.json')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def instrument_finish(source):
    """Observe completion without changing any media computation or original file."""
    matches=list(re.finditer(r'\bint\s+nc_finish_sequence\s*\([^)]*\)\s*\{([^{}]*)\}',source))
    if len(matches)!=1:raise ValueError('Expected one simple finish function')
    match=matches[0];body=match.group(1)
    if len(re.findall(r'\breturn\b',body))!=1:raise ValueError('Expected one finish return')
    changed=re.sub(r'\breturn\b','emit_text("DONE",4); return',body,count=1)
    result=source[:match.start(1)]+changed+source[match.end(1):]
    if result.replace('emit_text("DONE",4); return','return')!=source:raise ValueError('Instrumentation changed original media source')
    return result


def prompt(spec):
    from executable.contracts import initial
    from executable.device_contracts import INPUT_SNAPSHOT_DOC
    request=initial(spec)[1]['content']
    marker='Output AUDIO only.' if spec['modality']=='audio' else 'Output VISUAL frames only.'
    request=request.split(marker)[0].replace('Write the entire implementation yourself.','Write the controller using the linked functions.')
    system='''Write a C11 WebAssembly controller defining only void run(void). Return one complete fenced c program. Standard numerical/string headers are included automatically. The compiler supplies input_read(char *buffer,int capacity) and these linked output functions:
int nc_bit_pulse(int encoded_bit,int start_ms,int signal_ms,int gap_ms);
int nc_finish_sequence(int end_ms);
nc_bit_pulse appends one selected signal and its following gap, returning start_ms+signal_ms+gap_ms. Initialize the caller cursor to zero and pass the previous returned cursor as the next start_ms. encoded_bit is 0 or 1. signal_ms and gap_ms must both be positive; total end must not exceed 15000 ms. Call nc_finish_sequence exactly once after all pulses, passing the final returned cursor. It returns that same cursor. Do not call either output function afterward.
Do not define or access the linked functions' internals. Do not reference emit_pcm, emit_frame, emit_text, emit_frame_for_bit, nc_signal_segment, nc_gap_segment, output_cursor, finished, NC_F0 or NC_F1. No main, OS/file functions, external tools or raw output buffers. The library is supplied equally to both models; its implementation is not part of your answer.
'''+INPUT_SNAPSHOT_DOC
    if spec['modality']=='audio':
        request+=f"The supplied backend emits quarter-amplitude 8000-Hz PCM: bit 0 selects {spec['frequencies_hz'][0]} Hz and bit 1 selects {spec['frequencies_hz'][1]} Hz. Gaps are zero PCM; finish closes the sequence without additional audio. Do not implement waveform synthesis.\n"
    else:
        request+='The supplied backend emits 8x8 green/pink signal frames and black gaps at the requested timestamps. Finish emits the final black frame at the exact end. Do not implement pixel rendering.\n'
    return [{'role':'system','content':system},{'role':'user','content':request}]


def prepare(root):
    from executable.component_registry import load_bundle
    from executable.tasks import task,evaluation_messages
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    bundle=load_bundle(VISUAL)
    sources={'visual':bundle['source'],'audio':AUDIO.read_text()}
    used=set()
    for path in Path('artifacts/executable').rglob('spec.json'):
        spec=json.loads(path.read_text())
        if spec.get('kind')=='invented':used.add(tuple(spec['codebook'][c] for c in 'ABCD'))
    teacher=json.loads(Path('artifacts/executable/repair-distillation/pilot-1/plan.json').read_text())
    for split in teacher['splits'].values():
        for spec in split:used.add(tuple(spec['codebook'][c] for c in 'ABCD'))
    jobs=[];selected=[]
    for seed in range(17000,27000):
        spec=task('invented',seed,'visual');key=tuple(spec['codebook'][c] for c in 'ABCD')
        if key in used or len({sum(map(int,word))%2 for word in key})<2:continue
        inside=spec['bit_ms'] in [53,61] and spec['bit_gap_ms'] in [17,23] and spec['symbol_gap_ms'] in [83,97]
        if inside:continue
        used.add(key);selected.append(seed)
        dev,sealed=evaluation_messages(spec,seed,'bounded-lengths')
        for modality in ['visual','audio']:
            current=dict(spec,modality=modality)
            jobs.append({'id':f'{modality}-{seed}','spec':current,'messages':prompt(current),'development':dev,'sealed':sealed})
        if len(selected)==8:break
    if len(selected)!=8:raise ValueError('Insufficient new codebooks')
    for modality,source in sources.items():
        (root/f'{modality}-original.c').write_text(source)
        (root/f'{modality}-instrumented.c').write_text(instrument_finish(source))
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'jobs':jobs,'arms':['base','adapted'],
          'model_manifest':str(MODEL),'model_manifest_sha256':sha(MODEL),'adapter':str(ADAPTER),
          'adapter_sha256':sha(ADAPTER/'adapters.safetensors'),'generation_seed':98001,'temperature':0,'attempts':1,
          'backends':{m:{'source_sha256':sha(root/f'{m}-original.c'),'instrumented_sha256':sha(root/f'{m}-instrumented.c'),
                         'origin':'source-preserving model-authored function DAG' if m=='visual' else 'native register repair of model source; externally bound public carriers'} for m in sources},
          'visual_component':str(VISUAL),'audio_source':str(AUDIO),
          'audio_stress':'artifacts/executable/audio-register-repair/stress-20261124T195153754869Z/summary.json',
          'scope':'Controller transfer using supplied common pulse API. Native-assisted audio renderer is not neural acquisition or standalone media generation. No new training, retrieval, repair, or automatic vocabulary discovery. One adaptation seed. New interface prompts require new base controls.',
          'split_policy':'Eight mixed-parity whole codebooks excluded from prior spec.json records and teacher train/valid/test, with timings outside the teacher training Cartesian product. Same messages and common visual-derived 15-second capacity in both modalities. Each base/adapted prompt is frozen at registration.',
          'instrumentation':'Trusted backend emits DONE on finish; exact single marker required independently of media score. No mathematical/media code changed. Marker is not supplied in prompts. Source policy forbids direct emit_text. No hidden instruction changes or stronger media decoder.'}
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(json.dumps({'root':str(root),'seeds':selected,'jobs_per_arm':len(jobs)}),flush=True)


def original_style_messages(prototype,old_spec,spec):
    """Bind public constants in a frozen original request, not its algorithm."""
    messages=json.loads(json.dumps(prototype))
    if [m['role'] for m in messages]!=['system','user']:raise ValueError('Use only initial request messages')
    changes=[(json.dumps(old_spec['codebook']),json.dumps(spec['codebook'])),
             (f"Each bit has a {old_spec['bit_ms']} ms signal segment",f"Each bit has a {spec['bit_ms']} ms signal segment"),
             (f"The silence is {old_spec['bit_gap_ms']} ms between bits",f"The silence is {spec['bit_gap_ms']} ms between bits"),
             (f"but {old_spec['symbol_gap_ms']} ms after bit 3",f"but {spec['symbol_gap_ms']} ms after bit 3")]
    for old,new in changes:
        if messages[1]['content'].count(old)!=1:raise ValueError('Original request binding must be unique')
        messages[1]['content']=messages[1]['content'].replace(old,new,1)
    return messages


def prepare_style_diagnostic(root):
    parent=Path('artifacts/executable/controller-transfer/pilot-1')
    comparison=json.loads((parent/'comparison.json').read_text())
    if not comparison['complete']:raise ValueError('Finish primary comparison before registering diagnostic')
    plan=json.loads((parent/'plan.json').read_text());root=Path(root);root.mkdir(parents=True,exist_ok=False)
    corpus=Path('artifacts/executable/repair-distillation/pilot-1/corpus/train.jsonl')
    prototype=json.loads(corpus.read_text().splitlines()[0])['messages'][:2]
    old=json.loads(Path('artifacts/executable/repair-distillation/pilot-1/plan.json').read_text())['splits']['train'][0]
    jobs=[]
    for job in plan['jobs']:
        if job['spec']['modality']!='visual':continue
        current=json.loads(json.dumps(job));current['messages']=original_style_messages(prototype,old,job['spec']);jobs.append(current)
    for modality in plan['backends']:
        for suffix in ['original','instrumented']:
            (root/f'{modality}-{suffix}.c').write_bytes((parent/f'{modality}-{suffix}.c').read_bytes())
    plan.update(jobs=jobs,registered_utc=datetime.now(timezone.utc).isoformat(),parent=str(parent),
                request_prototype=str(corpus),request_prototype_sha256=sha(corpus),
                scope='Post-hoc paired request-formulation diagnostic on the primary cohort visual tasks. Original teacher request style versus the already scored clean API style. No training, source reference, renderer, verifier, generation budget or test-message changes. The old request also includes redundant pixel-device documentation; this does not isolate individual words or token count. Not an untouched generalization cohort.',
                split_policy='Reuse all eight observed primary visual specifications and exact messages, without success-based selection. Bind only the public codebook and three durations in the frozen original corpus request. Original incomplete snapshot documentation remains part of this explicitly historical formulation condition.')
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(json.dumps({'root':str(root),'jobs_per_arm':len(jobs),'scope':plan['scope']}),flush=True)


def evaluate(root,arm):
    from executable import experiment
    from executable.compiler_sdk import compile_program_v2
    from executable.component_policy import validate_controller
    from executable.model import CodeModel
    from executable.prompts import extract_final
    from executable.pulse_contract import DECLARATIONS
    from executable.verifiers import verify
    root=Path(root);plan=json.loads((root/'plan.json').read_text())
    if sha(plan['model_manifest'])!=plan['model_manifest_sha256'] or sha(Path(plan['adapter'])/'adapters.safetensors')!=plan['adapter_sha256']:
        raise ValueError('Registered weights/manifest changed')
    sources={}
    for modality,entry in plan['backends'].items():
        path=root/f'{modality}-instrumented.c'
        if sha(path)!=entry['instrumented_sha256']:raise ValueError('Registered backend changed')
        sources[modality]=path.read_text()
    model=CodeModel(plan['model_manifest'],plan['adapter'] if arm=='adapted' else None)
    directory=root/arm;directory.mkdir(exist_ok=False);results=[]
    for job in plan['jobs']:
        spec=job['spec'];modality=spec['modality'];source=sources[modality]
        def compile_candidate(candidate,language,target):
            if language!='c':raise ValueError('This condition requires a C controller')
            validate_controller(candidate,extra_forbidden=['nc_signal_segment','nc_gap_segment','output_cursor','finished','NC_F0','NC_F1'])
            # Reject function definitions rather than silently accepting a replaced backend.
            if re.search(r'\b(?:nc_bit_pulse|nc_finish_sequence)\s*\([^;{}]*\)\s*\{',candidate):raise ValueError('Do not redefine supplied functions')
            target=Path(target);(target/'candidate.c').write_text(candidate);(target/'linked-function.c').write_text(source)
            config='' if modality=='visual' else f"#define NC_F0 {spec['frequencies_hz'][0]}\n#define NC_F1 {spec['frequencies_hz'][1]}\n"
            (target/'backend-config.h').write_text(config);(target/'pulse-contract.h').write_text(DECLARATIONS)
            return compile_program_v2(config+DECLARATIONS+source+'\n'+candidate,'c',target)
        def checked_verify(target,spec,message,execution):
            verdict=verify(target,spec,message,execution)
            marker=(Path(target)/'text.txt').read_text() if (Path(target)/'text.txt').exists() else None
            verdict['completion_marker_passed']=marker=='DONE'
            if marker!='DONE':verdict.update(passed=False,error='Expected exactly one observed finish call; '+str(verdict.get('error','')))
            return verdict
        experiment.compile_program=compile_candidate;experiment.extract=extract_final;experiment.verify=checked_verify
        experiment.evaluation_messages=lambda *_: (job['development'],job['sealed'])
        if arm=='adapted':
            baseline=root/'base'/job['id']
            if not (baseline/'metrics.json').exists():raise ValueError('Complete baseline first')
            if json.loads((baseline/'attempt-0/messages.json').read_text())!=job['messages']:raise ValueError('Baseline prompt drift')
        result=experiment.trial(model,spec,directory/job['id'],spec['seed'],attempts=1,temperature=0,
            evaluation_profile='bounded-lengths',starting_messages=job['messages'],generation_seed=plan['generation_seed'],
            components=[plan['backends'][modality]|{'scope':plan['scope']}])
        results.append({'job':job['id'],'modality':modality,'success':result['success']})
        save(directory/'summary.json',{'arm':arm,'completed':len(results),'success':sum(r['success'] for r in results),'results':results})


def summarize(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text());rows=[];checks=[]
    for arm in plan['arms']:
        for modality in ['visual','audio']:
            items=[];details=[]
            expected=sum(job['spec']['modality']==modality for job in plan['jobs'])
            for job in plan['jobs']:
                if job['spec']['modality']!=modality:continue
                path=root/arm/job['id']/'metrics.json'
                if path.exists():
                    item=json.loads(path.read_text());items.append(item)
                    attempt=item['attempts'][0];feedback=attempt['feedback']
                    generation=json.loads((path.parent/'attempt-0/generation.json').read_text())
                    stage='verified' if item['success'] else ('parse_or_interface' if feedback.get('error') else ('compilation' if not feedback.get('compilation',{}).get('ok') else ('sealed' if attempt.get('development_passed') else 'development')))
                    details.append({'job':job['id'],'success':item['success'],'stage':stage,
                                    'hit_token_cap':generation.get('hit_token_cap'),'generated_tokens':generation['generated_tokens'],
                                    'error':feedback.get('error'),'compiled':bool(feedback.get('compilation',{}).get('ok')),
                                    'development_errors':[x['verification'].get('error') for x in feedback.get('development',[])],
                                    'sealed_errors':[x['verification'].get('error') for x in attempt.get('sealed',[])]})
            rows.append({'arm':arm,'modality':modality,'expected':expected,'completed':len(items),'success':sum(x['success'] for x in items),'tokens':sum(x['total_generated_tokens'] for x in items),
                         'truncated':sum(bool(x['hit_token_cap']) for x in details),'compiled':sum(x['compiled'] for x in details),'trials':details})
    for job in plan['jobs']:
        paths=[root/arm/job['id'] for arm in plan['arms']]
        if not all((p/'metrics.json').exists() for p in paths):continue
        prompts=[json.loads((p/'attempt-0/messages.json').read_text()) for p in paths]
        generations=[json.loads((p/'attempt-0/generation.json').read_text()) for p in paths]
        manifests=[json.loads((p/'evaluation_manifest.json').read_text()) for p in paths]
        checks.append({'job':job['id'],'identical_messages':prompts[0]==prompts[1]==job['messages'],
                       'identical_prompt_token_ids':generations[0]['prompt_token_ids']==generations[1]['prompt_token_ids'],
                       'identical_evaluation_manifest':manifests[0]==manifests[1],
                       'matched_sampler':all(generations[0].get(k)==generations[1].get(k) for k in ['seed','temperature','top_p','top_k','max_tokens']),
                       'matched_base_and_template':all(generations[0].get(k)==generations[1].get(k) for k in ['model_revision','chat_template_sha256']),
                       'registered_adapter':generations[0].get('adapter') is None and generations[1].get('adapter_weights_sha256')==plan['adapter_sha256']})
    result={'complete':all(row['completed']==row['expected'] for row in rows),'rows':rows,'paired_input_checks':checks,'scope':plan['scope']}
    if checks and not all(all(c[k] for k in ['identical_messages','identical_prompt_token_ids','identical_evaluation_manifest','matched_sampler','matched_base_and_template','registered_adapter']) for c in checks):raise ValueError('Pair mismatch')
    save(root/'comparison.json',result);print(json.dumps(result,indent=2))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','prepare-style','evaluate','summarize']);parser.add_argument('--root',type=Path,required=True);parser.add_argument('--arm',choices=['base','adapted']);args=parser.parse_args()
    if args.action=='prepare':prepare(args.root)
    elif args.action=='prepare-style':prepare_style_diagnostic(args.root)
    elif args.action=='summarize':summarize(args.root)
    elif args.arm:evaluate(args.root,args.arm)
    else:parser.error('evaluate requires --arm')


if __name__=='__main__':main()
