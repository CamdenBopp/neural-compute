"""Explicit off-policy native-teacher distillation; never neural acquisition data."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import tarfile

TEACHER = Path('artifacts/executable/native-repair/20261124T174223153636Z/search/attempt-17/candidate.c')
COMPONENT = Path('artifacts/executable/components/ec3dd8f7828bb1ae644722338d564025495931ceb81b6439c906ea2a102917ce')
MODEL = Path('artifacts/executable/model-qwen3-4b.json')


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2)+'\n')


def specialize(source, spec):
    """Bind public constants in the frozen native-repaired source, not its logic."""
    codebook='const char *codebook[] = {'+', '.join(json.dumps(spec['codebook'][letter]) for letter in 'ABCD')+'};'
    source, count = re.subn(r'const char \*codebook\[\] = \{[^;]+\};', lambda _:codebook, source)
    if count != 1:raise ValueError('Teacher codebook binding must be unique')
    call=f"nc_bit_pulse(encoded_bit, timestamp, {spec['bit_ms']}, (j == 2 ? {spec['symbol_gap_ms']} : {spec['bit_gap_ms']}))"
    source, count = re.subn(r'nc_bit_pulse\(encoded_bit, timestamp, 73, \(j == 2 \? 83 : 23\)\)',lambda _:call,source)
    if count != 1:raise ValueError('Teacher duration binding must be unique')
    return source


def prompt(spec, bundle):
    from executable.contracts import initial
    from executable.pulse_contract import DOMAIN_DOC
    chat=initial(spec)
    chat[0]['content']='\n'.join(line for line in chat[0]['content'].splitlines() if not re.search(r'\bemit_frame\s*\(',line))
    chat[0]['content']+='\nPreviously model-authored functions are already linked: '+bundle['root']['signature']+'\nTheir tested contract: '+json.dumps(bundle['root']['contract'])+'\n'+DOMAIN_DOC
    chat[0]['content']+='\nDefine only the controller void run(void). Call nc_bit_pulse and nc_finish_sequence for all output; do not redefine these functions or reference raw devices, emit_frame_for_bit, nc_signal_segment or nc_gap_segment. Use returned timestamps to update caller variables. Standard numerical headers are automatically included.'
    chat[1]['content']=chat[1]['content'].replace('Write the entire implementation yourself.','Write the control logic using the linked functions.')
    return chat


def select_specs():
    from executable.tasks import task
    selected={};used=set()
    for split,start,count in [('train',9000,16),('valid',10000,4),('test',12000,8)]:
        rows=[]
        for seed in range(start,start+10000):
            spec=task('invented',seed,'visual');signature=tuple(spec['codebook'].values())
            parity={sum(map(int,word))%2 for word in signature}
            inside=spec['bit_ms'] in [53,61] and spec['bit_gap_ms'] in [17,23] and spec['symbol_gap_ms'] in [83,97]
            if signature in used or len(parity)<2 or (inside if split=='test' else not inside):continue
            rows.append(spec);used.add(signature)
            if len(rows)==count:break
        if len(rows)!=count:raise ValueError('Insufficient split candidates')
        selected[split]=rows
    return selected


def prepare(root):
    from executable.compiler_sdk import compile_program_v2
    from executable.component_registry import load_bundle
    from executable.runtime import execute
    from executable.tasks import evaluation_messages
    from executable.verifiers import verify
    from executable.pulse_contract import DECLARATIONS
    from executable.stress import capacity
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    source=TEACHER.read_text();bundle=load_bundle(COMPONENT);splits=select_specs()
    # Abort before recording a fresh test if any selected seed was already run.
    prior={json.loads(p.read_text()).get('seed') for p in Path('artifacts/executable').rglob('spec.json')}
    if any(spec['seed'] in prior for spec in splits['test']):raise ValueError('Test seed already appears in existing execution history')
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'teacher':str(TEACHER),'teacher_sha256':hashlib.sha256(source.encode()).hexdigest(),
          'component':str(COMPONENT),'model_manifest':str(MODEL),'splits':splits,'generation_seed':91001,
          'training':{'iterations':80,'seed':7101,'learning_rate':0.00001,'trainable_layers':2,'batch_size':1},
          'evaluation':{'arms':['base','adapted'],'temperature':0,'candidates':1,'message_profile':'bounded-lengths'},
          'scope':'Off-policy native-repaired teacher, specialized by replacing public codebook and timing constants only. Explicit fixed vocabulary. Frozen-model comparison tests adaptation, not autonomous discovery or cross-modal transfer. No unrelated-training control in this pilot.',
          'split_policy':'Disjoint whole codebooks. Train/valid use bit 53/61, bit-gap17/23, symbol-gap83/97. Test excludes that timing Cartesian product. Existing seed617 is not a test. Test programs or scores never supplied to training.'}
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for p in Path('executable').glob('*.py'):archive.add(p,arcname=str(p))
    data=root/'corpus';data.mkdir();inventory=[];rows={'train':[],'valid':[]}
    for split in rows:
        for spec in splits[split]:
            target=root/'teachers'/f"{split}-{spec['seed']}";target.mkdir(parents=True)
            candidate=specialize(source,spec);(target/'candidate.c').write_text(candidate);save(target/'spec.json',spec)
            compiled=compile_program_v2(DECLARATIONS+bundle['source']+'\n'+candidate,'c',target)
            if not compiled['ok']:raise ValueError('Teacher specialization did not compile: '+str(target))
            dev,sealed=evaluation_messages(spec,spec['seed'],'bounded-lengths')
            messages=list(dict.fromkeys(dev+sealed+list('ABCD')+[a+b for a in 'ABCD' for b in 'ABCD']))
            outcomes=[]
            for i,message in enumerate(messages):
                output=target/f'case-{i}';execution=execute(target/'program.wasm',message,output,seed=spec['seed']);verdict=verify(output,spec,message,execution)
                save(output/'verification.json',verdict);outcomes.append({'message':message,'execution':execution,'verification':verdict})
            record={'source_origin':'native-parameterized-repair-teacher','on_policy_rl_eligible':False,'source_modified':True,
                    'teacher':str(TEACHER),'teacher_sha256':plan['teacher_sha256'],'transformation':'Public codebook and three duration constants only; native specialization, not model output.',
                    'maximum_labels':capacity(spec),'passed':sum(o['verification']['passed'] for o in outcomes),'total':len(outcomes),'outcomes':outcomes}
            save(target/'provenance.json',record)
            if record['passed']!=record['total']:raise ValueError('Specialized teacher failed independent verification: '+str(target))
            chat=prompt(spec,bundle);rows[split].append({'messages':chat+[{'role':'assistant','content':'```c\n'+candidate+'\n```'}]})
            inventory.append({'split':split,'task_seed':spec['seed'],'kind':'invented','modality':'visual','source':str(target.resolve()),
                              'target_type':'explicit_off_policy_native_teacher_controller','source_origin':record['source_origin'],'on_policy_rl_eligible':False,
                              'components':[node['sha256'] for node in bundle['nodes']]})
            print(json.dumps({'teacher_seed':spec['seed'],'split':split,'passed':record['passed'],'total':record['total']}),flush=True)
    for split in rows:(data/(split+'.jsonl')).write_text(''.join(json.dumps(row)+'\n' for row in rows[split]))
    (data/'trajectories.jsonl').write_text('')
    manifest={'train':len(rows['train']),'valid':len(rows['valid']),'trajectories':0,'inventory':inventory,
              'validation_seeds':[spec['seed'] for spec in splits['valid']],
              'file_sha256':{name+'.jsonl':hashlib.sha256((data/(name+'.jsonl')).read_bytes()).hexdigest() for name in ['train','valid','trajectories']},
              'policy':'Explicit opt-in synthetic teacher corpus. No literal neural-policy actions. Candidate-only targets with the same linked-function contract used in evaluation. No test targets or execution feedback.'}
    save(data/'manifest.json',manifest)
    print(root,flush=True)


def evaluate(root,arm):
    from executable import experiment
    from executable.compiler_sdk import compile_program_v2
    from executable.component_registry import load_bundle
    from executable.component_policy import validate_controller
    from executable.model import CodeModel
    from executable.prompts import extract_final
    from executable.pulse_contract import DECLARATIONS
    root=Path(root);plan=json.loads((root/'plan.json').read_text());bundle=load_bundle(plan['component'])
    adapter=root/'adapter' if arm=='adapted' else None
    if adapter:
        status=json.loads((adapter/'status.json').read_text())
        if status['returncode']!=0:raise ValueError('Training did not complete successfully')
    directory=root/arm;directory.mkdir(exist_ok=False)
    def compile_candidate(source,language,target):
        if language!='c':raise ValueError('Controller condition requires C')
        validate_controller(source,extra_forbidden=['nc_signal_segment','nc_gap_segment'])
        target=Path(target);(target/'candidate.c').write_text(source);(target/'linked-function.c').write_text(bundle['source']);(target/'pulse-contract.h').write_text(DECLARATIONS)
        return compile_program_v2(DECLARATIONS+bundle['source']+'\n'+source,'c',target)
    experiment.compile_program=compile_candidate;experiment.initial=lambda spec,library=None:prompt(spec,bundle);experiment.extract=extract_final
    model=CodeModel(plan['model_manifest'],str(adapter) if adapter else None);results=[]
    components=[{'entry':plan['component'],'sha256':bundle['nodes'][-1]['sha256'],'scope':'Explicit fixed vocabulary; equal in base/adapted arms.'}]
    for spec in plan['splits']['test']:
        if arm=='adapted':
            baseline=root/'base'/str(spec['seed'])
            if not (baseline/'metrics.json').exists():raise ValueError('Finish frozen baseline before adapted evaluation')
            if json.loads((baseline/'spec.json').read_text())!=spec:raise ValueError('Baseline specification differs from registered test')
            frozen=json.loads((baseline/'attempt-0/messages.json').read_text())
            if [message['role'] for message in frozen]!=['system','user']:raise ValueError('Reuse only the initial baseline request')
            experiment.initial=lambda spec,library=None,chat=frozen:json.loads(json.dumps(chat))
        result=experiment.trial(model,spec,directory/str(spec['seed']),spec['seed'],attempts=1,temperature=0,
                                evaluation_profile='bounded-lengths',generation_seed=plan['generation_seed'],components=components)
        results.append(result);save(directory/'summary.json',{'arm':arm,'completed':len(results),'success':sum(r['success'] for r in results),'results':results})
    print(json.dumps({'arm':arm,'success':sum(r['success'] for r in results),'total':len(results)}),flush=True)


def summarize(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text());expected={spec['seed'] for spec in plan['splits']['test']};arms={}
    for arm in plan['evaluation']['arms']:
        trials=[]
        for seed in sorted(expected):
            path=root/arm/str(seed)/'metrics.json'
            if not path.exists():continue
            result=json.loads(path.read_text());attempt=result['attempts'][0];feedback=attempt['feedback']
            generation=json.loads((path.parent/'attempt-0/generation.json').read_text())
            stage='verified' if result['success'] else ('interface_or_parse' if 'error' in feedback else ('compilation' if not feedback.get('compilation',{}).get('ok') else 'verification'))
            trials.append({'seed':seed,'success':result['success'],'stage':stage,'tokens':generation['generated_tokens'],
                           'generation_seconds':generation['seconds'],'hit_token_cap':generation.get('hit_token_cap'),
                           'peak_mlx_bytes':generation.get('peak_mlx_bytes'),'error':feedback.get('error'),
                           'development_errors':[item['verification'].get('error') for item in feedback.get('development',[])],
                           'provenance':str(path)})
        arms[arm]={'completed':len(trials),'expected':len(expected),'success':sum(row['success'] for row in trials),
                   'compiled':sum(row['stage'] in ['verified','verification'] for row in trials),'truncated':sum(bool(row['hit_token_cap']) for row in trials),'trials':trials}
    result={'arms':arms,'complete':all(arm['completed']==len(expected) for arm in arms.values()),
            'scope':plan['scope'],'test_seed_policy':plan['split_policy']}
    save(root/'comparison.json',result);print(json.dumps(result,indent=2))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','base','adapted','summarize']);parser.add_argument('--root',type=Path,required=True)
    args=parser.parse_args()
    if args.action=='prepare':prepare(args.root)
    elif args.action=='summarize':summarize(args.root)
    else:evaluate(args.root,args.action)


if __name__=='__main__':main()
