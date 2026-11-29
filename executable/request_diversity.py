"""Matched-target request-diversity training; no operator or teacher-code changes."""
import argparse
from datetime import datetime,timezone
import hashlib,json,subprocess,sys,tarfile
import shutil
from pathlib import Path

from executable.experiment import save
from executable.controller_transfer import MODEL,ADAPTER,prompt,sha

TEACHER=Path('artifacts/executable/repair-distillation/pilot-1')


def prepare(root,assignment='alternating',reuse_seed_7102=None):
    if assignment not in ['alternating','length-aligned']:raise ValueError('Unknown request assignment')
    from executable.tasks import task
    from executable.corpus import inspect_corpus
    from executable.serialization import audit_chat_target
    from mlx_lm.utils import load_tokenizer
    from mlx_lm.tuner.datasets import ChatDataset
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    original=TEACHER/'corpus';manifest=json.loads((original/'manifest.json').read_text())
    quality,payloads=inspect_corpus(original,manifest)
    specs=json.loads((TEACHER/'plan.json').read_text())['splits']
    model=json.loads(MODEL.read_text());config=json.loads((Path(model['path'])/'config.json').read_text())
    tokenizer=load_tokenizer(model['path'],eos_token_ids=config.get('eos_token_id'))
    assignments=[];audits=[]
    for variant in ['single','mixed']:
        target=root/'corpora'/variant;target.mkdir(parents=True)
        for split in ['train','valid']:
            rows=[json.loads(line) for line in payloads[split+'.jsonl'].decode().splitlines()]
            if variant=='single':(target/(split+'.jsonl')).write_bytes(payloads[split+'.jsonl'])
            else:
                for index,(row,spec) in enumerate(zip(rows,specs[split],strict=True)):
                    parent=[json.loads(line) for line in payloads[split+'.jsonl'].decode().splitlines()][index]
                    selected=index%2==0 if assignment=='alternating' else index<len(rows)//2
                    style='new' if selected else 'original'
                    if style=='new':row['messages']=prompt(spec)+[row['messages'][-1]]
                    if row['messages'][-1]!=parent['messages'][-1]:raise ValueError('Assistant target changed')
                    assignments.append({'split':split,'seed':spec['seed'],'style':style})
                (target/(split+'.jsonl')).write_text(''.join(json.dumps(row)+'\n' for row in rows))
        (target/'trajectories.jsonl').write_bytes((original/'trajectories.jsonl').read_bytes())
        copied=json.loads(json.dumps(manifest))
        if variant=='mixed':copied.update(prompt_styles=assignments,policy=manifest['policy']+' Mixed request formulations; assistant targets and source modules are unchanged.')
        copied['file_sha256']={name:sha(target/name) for name in ['train.jsonl','valid.jsonl','trajectories.jsonl']}
        save(target/'manifest.json',copied);inspect_corpus(target,copied)
    for split in ['train','valid']:
        old=[json.loads(line) for line in (root/'corpora/single'/f'{split}.jsonl').read_text().splitlines()]
        new=[json.loads(line) for line in (root/'corpora/mixed'/f'{split}.jsonl').read_text().splitlines()]
        for index,(a,b) in enumerate(zip(old,new,strict=True)):
            audit_chat_target(tokenizer,a);audit_chat_target(tokenizer,b)
            ta,oa=ChatDataset([a],tokenizer,mask_prompt=True).process(a)
            tb,ob=ChatDataset([b],tokenizer,mask_prompt=True).process(b)
            if list(ta[oa:])!=list(tb[ob:]):raise ValueError('Masked target tokens differ')
            if max(len(ta),len(tb))>4096:raise ValueError('Context would be truncated')
            audits.append({'split':split,'row':index,'target_tokens':len(ta)-oa,'target_ids_sha256':hashlib.sha256(json.dumps(list(ta[oa:])).encode()).hexdigest(),
                           'single_context_tokens':len(ta),'mixed_context_tokens':len(tb),'identical_target_ids':True})
    orders={}
    for split in ['train','valid']:
        records=[row for row in audits if row['split']==split]
        orders[split]={variant:sorted(range(len(records)),key=lambda i:records[i][variant+'_context_tokens']) for variant in ['single','mixed']}
        if assignment=='length-aligned' and orders[split]['single']!=orders[split]['mixed']:
            raise ValueError('Length-aligned assignment did not preserve stock-trainer example order')
    # Reserve an untouched cohort now, before any new weight updates or diagnostics.
    used=set()
    for path in Path('artifacts/executable').rglob('spec.json'):
        spec=json.loads(path.read_text())
        if spec.get('kind')=='invented':used.add(tuple(spec['codebook'][c] for c in 'ABCD'))
    prospective=[]
    for seed in range(19000,29000):
        spec=task('invented',seed,'visual');key=tuple(spec['codebook'][c] for c in 'ABCD')
        if key in used or len({sum(map(int,word))%2 for word in key})<2:continue
        if spec['bit_ms'] in [53,61] and spec['bit_gap_ms'] in [17,23] and spec['symbol_gap_ms'] in [83,97]:continue
        prospective.append(spec);used.add(key)
        if len(prospective)==8:break
    if len(prospective)!=8:raise ValueError('Insufficient untouched codebooks')
    train_targets=sum(row['target_tokens'] for row in audits if row['split']=='train')
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'model_manifest':str(MODEL),'model_manifest_sha256':sha(MODEL),
          'teacher_corpus':str(original),'teacher_preflight':quality,'assignments':assignments,'target_audits':audits,
          'training':{'seeds':[7101,7102],'variants':['single','mixed'],'iterations':80,'batch_size':1,'learning_rate':1e-5,'trainable_layers':2,'mask_prompt':True,'max_seq_length':4096,
                      'target_tokens_per_dataset_pass':train_targets,'expected_target_tokens_over_five_passes':5*train_targets},
          'reuse_single_7101':{'adapter':str(ADAPTER),'adapter_sha256':sha(ADAPTER/'adapters.safetensors'),'provenance':str(ADAPTER/'provenance.json')},
          'assignment_policy':assignment,'length_sorted_example_orders':orders,
          'prospective_specs':prospective,
          'evaluation_recipe':'Freeze final iteration80 adapters only. Diagnostic reuse of all original/new visual and new audio requests from controller-transfer pilot/wording diagnostic, then run the reserved eight codebooks in all three conditions with frozen-base and both training seeds. No Morse training or media-generator targets. Evaluate retention separately; do not select checkpoints using tests.',
          'scope':'Request-diversity pilot with two adaptation seeds. Same 16 train/4 validation native-teacher C targets, file row order, base model and training hyperparameters. Mixed condition changes 8/16 train and 2/4 validation requests. Assignment policy: '+assignment+'. Target token IDs are identical per row; input token budgets and FLOPs are not matched. Stock length-sorted example orders are recorded explicitly. No new computational primitive or architecture.',
          'limitations':'Fixed three-bit graph and explicit provided function vocabulary; tests must not be described as operation discovery or standalone generation. Reusing one existing seed saves training but is not a new replication of that checkpoint.'}
    if reuse_seed_7102 is not None:plan['reuse_single_7102']=reuse_seed_7102
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(json.dumps({'root':str(root),'train':16,'valid':4,'target_token_ids_matched':len(audits),'target_tokens_per_pass':train_targets,'reserved_seeds':[s['seed'] for s in prospective]}),flush=True)


def train(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text())
    if sha(MODEL)!=plan['model_manifest_sha256'] or sha(ADAPTER/'adapters.safetensors')!=plan['reuse_single_7101']['adapter_sha256']:raise ValueError('Registered model/control changed')
    completed=[{'variant':'single','seed':7101,'reused':True,'adapter':str(ADAPTER)}]
    if plan.get('reuse_single_7102'):
        reused=plan['reuse_single_7102']
        if sha(Path(reused['adapter'])/'adapters.safetensors')!=reused['adapter_sha256']:raise ValueError('Registered seed7102 control changed')
        completed.append({'variant':'single','seed':7102,'reused':True,'adapter':reused['adapter']})
    for seed in plan['training']['seeds']:
        for variant in plan['training']['variants']:
            if any(item['seed']==seed and item['variant']==variant for item in completed):continue
            output=root/'adapters'/f'{variant}-{seed}'
            command=[sys.executable,'-B','-m','executable.train','--data',str(root/'corpora'/variant),'--model-manifest',str(MODEL),'--output',str(output),'--iters','80','--seed',str(seed),'--loss-policy','stock']
            save(root/'training-status.json',{'state':'running','variant':variant,'seed':seed,'completed':completed,'command':command})
            with (root/f'train-{variant}-{seed}.log').open('xb') as log:result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
            if result.returncode:
                save(root/'training-status.json',{'state':'failed','variant':variant,'seed':seed,'completed':completed,'returncode':result.returncode});raise RuntimeError('Training failed; artifacts preserved')
            completed.append({'variant':variant,'seed':seed,'reused':False,'adapter':str(output),'adapter_sha256':sha(output/'adapters.safetensors')})
    save(root/'training-status.json',{'state':'complete','completed':completed})


def prepare_order_control(root):
    pilot=Path('artifacts/executable/request-diversity/pilot-1');adapter=pilot/'adapters/single-7102'
    if json.loads((adapter/'status.json').read_text())['returncode']!=0:raise ValueError('Finish the seed7102 single-style control first')
    for name in ['train.jsonl','valid.jsonl']:
        if (adapter/'corpus'/name).read_bytes()!=(TEACHER/'corpus'/name).read_bytes():raise ValueError('Control corpus differs')
    prepare(root,assignment='length-aligned',reuse_seed_7102={'adapter':str(adapter),'adapter_sha256':sha(adapter/'adapters.safetensors'),
            'scope':'Same completed single-style7102 control, same original corpus; reused to avoid duplicate training.'})


def freeze_diagnostic(root):
    root=Path(root);registered=json.loads((root/'plan.json').read_text());status=json.loads((root/'training-status.json').read_text())
    if status['state']!='complete':raise ValueError('Finish all registered training runs before evaluating any')
    output=root/'diagnostic';output.mkdir(exist_ok=False)
    primary=Path('artifacts/executable/controller-transfer/pilot-1');original=Path('artifacts/executable/controller-transfer/wording-diagnostic-1')
    template=json.loads((primary/'plan.json').read_text());jobs=[]
    model=json.loads(MODEL.read_text())
    for parent,label in [(primary,'new'),(original,'original')]:
        prior=json.loads((parent/'plan.json').read_text())
        for job in prior['jobs']:
            item=json.loads(json.dumps(job));item['id']=label+'-'+job['id']
            item['request_condition']=label+'-'+job['spec']['modality']
            item['base_trial']=str(parent/'base'/job['id']);item['single_7101_trial']=str(parent/'adapted'/job['id']);jobs.append(item)
    actors=[]
    for actor in status['completed']:
        path=Path(actor['adapter']);training=json.loads((path/'status.json').read_text())
        if training['returncode']!=0:raise ValueError('A registered training run failed')
        actors.append(actor|{'adapter_sha256':sha(path/'adapters.safetensors')})
        if actor['reused']:continue
        name=f"{actor['variant']}-{actor['seed']}";target=output/name;target.mkdir();(target/'base').mkdir()
        checks=[]
        for job in jobs:
            baseline=Path(job['base_trial']);reference=Path(job['single_7101_trial'])
            for source in [baseline,reference]:
                if json.loads((source/'attempt-0/messages.json').read_text())!=job['messages']:raise ValueError('Reused request mismatch')
                if json.loads((source/'spec.json').read_text())!=job['spec']:raise ValueError('Reused specification mismatch')
                manifest=json.loads((source/'evaluation_manifest.json').read_text())
                if manifest['development']!=job['development'] or manifest['sealed']!=job['sealed']:raise ValueError('Reused evaluation messages differ')
                generation=json.loads((source/'attempt-0/generation.json').read_text())
                expected={'model_revision':model['revision'],'chat_template_sha256':model['tokenizer_override']['template_sha256'],
                          'seed':template['generation_seed'],'temperature':0,'top_p':1,'top_k':0,'max_tokens':3600}
                if any(generation.get(k)!=v for k,v in expected.items()):raise ValueError('Reused actor, template or sampler differs')
            reference_generation=json.loads((reference/'attempt-0/generation.json').read_text())
            if reference_generation['adapter_weights_sha256']!=registered['reuse_single_7101']['adapter_sha256']:raise ValueError('Reused single-style actor differs')
            generation=json.loads((baseline/'attempt-0/generation.json').read_text())
            if generation['adapter'] is not None:raise ValueError('Frozen baseline must have no adapter')
            (target/'base'/job['id']).symlink_to(baseline.resolve(),target_is_directory=True)
            checks.append({'job':job['id'],'baseline':str(baseline),'messages_sha256':sha(baseline/'attempt-0/messages.json'),
                           'generation_sha256':sha(baseline/'attempt-0/generation.json'),'evaluation_manifest_sha256':sha(baseline/'evaluation_manifest.json')})
        for modality in template['backends']:
            for suffix in ['original','instrumented']:
                shutil.copyfile(primary/f'{modality}-{suffix}.c',target/f'{modality}-{suffix}.c')
        plan=json.loads(json.dumps(template));plan.update(jobs=jobs,adapter=str(path),adapter_sha256=actors[-1]['adapter_sha256'],
            registered_utc=datetime.now(timezone.utc).isoformat(),scope='Request-diversity diagnostic on all 24 previously observed requests (original visual, new visual, new audio). Frozen pretrained baselines are explicitly reused by immutable-path references and checked messages/specifications. New final-80 adapter, no repair or model selection. Not an untouched generalization cohort.',
            split_policy='Same eight previously observed codebooks and exact messages; separate reserved cohort remains untouched.')
        save(target/'plan.json',plan);save(target/'baseline-reuse.json',{'checks':checks,'scope':'Existing completed frozen-policy generations; not new independent samples or fresh timing measurements.'})
    save(output/'plan.json',{'registered_utc':datetime.now(timezone.utc).isoformat(),'actors':actors,'jobs':jobs,
        'scope':'Execute three new final checkpoints only; compare with the frozen baseline and the existing single-style7101 predictions. No checkpoint selection. Prospective reserved tests are not included in this diagnostic.',
        'training_plan_sha256':sha(root/'plan.json'),'reserved_seeds':[s['seed'] for s in registered['prospective_specs']]})
    with tarfile.open(output/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(json.dumps({'diagnostic':str(output),'new_actors':sum(not actor['reused'] for actor in actors),'requests_per_actor':len(jobs)}),flush=True)


def evaluate_diagnostic(root):
    root=Path(root);output=root/'diagnostic';plan=json.loads((output/'plan.json').read_text());completed=[]
    for actor in plan['actors']:
        if actor['reused']:continue
        name=f"{actor['variant']}-{actor['seed']}";target=output/name
        jobs=json.loads((target/'plan.json').read_text())['jobs']
        already_complete=all((target/'adapted'/job['id']/'metrics.json').is_file() for job in jobs)
        if not already_complete:
            if (target/'adapted').exists():raise RuntimeError('Incomplete prior actor evaluation; preserve its history and inspect its live process before explicit recovery: '+name)
            if shutil.disk_usage(root).free<192*1024**2:
                save(output/'status.json',{'state':'storage_wait','next':name,'completed':completed})
                raise RuntimeError('Insufficient space for another complete model evaluation; no new proposal started')
            save(output/'status.json',{'state':'running','current':name,'completed':completed})
            command=[sys.executable,'-B','-m','executable.controller_transfer','evaluate','--root',str(target),'--arm','adapted']
            with (target/'evaluation.log').open('xb') as log:result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
            if result.returncode:raise RuntimeError('Diagnostic infrastructure failed: '+name)
        with (target/'comparison.log').open('ab') as log:
            result=subprocess.run([sys.executable,'-B','-m','executable.controller_transfer','summarize','--root',str(target)],stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError('Diagnostic comparison failed: '+name)
        completed.append(name)
    save(output/'status.json',{'state':'complete','completed':completed})


def evaluate_all(root):
    for name in ['pilot-1','order-control-1']:evaluate_diagnostic(Path(root)/name)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','prepare-order-control','train','freeze-diagnostic','evaluate-diagnostic','evaluate-all']);parser.add_argument('--root',type=Path,required=True);args=parser.parse_args()
    {'prepare':prepare,'prepare-order-control':prepare_order_control,'train':train,'freeze-diagnostic':freeze_diagnostic,'evaluate-diagnostic':evaluate_diagnostic,'evaluate-all':evaluate_all}[args.action](args.root)
