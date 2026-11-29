"""Frozen H1 priors versus native search at matched primitive-call budgets."""
import argparse
from datetime import datetime, timezone
import gc
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import time
import numpy as np

from phase2.control_tasks import execute, independent_join, task_splits
from phase2.guided_search import search

PARENT = Path('artifacts/phase2/adaptive_controller/20261124T115617491791Z')
AUDIT = Path('artifacts/phase2/controller_benchmark_audit/20261124T115321359925Z/metrics.json')
AFTER = Path('artifacts/executable/morse-controller/role-binding-1')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n')


def groups():
    split = task_splits('free')
    return {'iid': split['training'], 'combinations': split['combinations'],
            'balanced': split['balanced'], **{'long_' + k:v for k,v in split['long'].items()}}


def coordinates(seed, family_index, task_index):
    rng = np.random.default_rng(np.random.SeedSequence([29001, seed, family_index, task_index]))
    return rng.uniform(-.75,.75,(16,2)), rng.uniform(-.75,.75,(512,2))


def prepare(root):
    root = Path(root)
    original = json.loads((PARENT/'configuration.json').read_text())
    source_audit = []
    for name in ['phase2/adaptive.py','phase2/control_env.py','phase2/control_tasks.py']:
        if sha(name) != original['source_sha256'][name]:
            raise ValueError('Historical policy/environment source changed: ' + name)
        source_audit.append({'source':name,'sha256':sha(name)})
    old = json.loads((PARENT/'metrics.json').read_text())
    actors = []
    for seed in [101,202,303]:
        for method in ['uniform','residual']:
            actors.append({'id':f'{method}-{seed}','method':method,'seed':seed,'checkpoint':None})
        for recurrent in [True,False]:
            policy = 'recurrent' if recurrent else 'state_only'
            key = f'free/seed-{seed}/{policy}'
            path = PARENT/f'free-seed-{seed}-{policy}.safetensors'
            checksum = old['models'][key]['checkpoint_sha256']
            if sha(path) != checksum:
                raise ValueError('Original frozen checkpoint changed')
            actors.append({'id':f'{policy}-{seed}','method':'neural','seed':seed,
                           'recurrent':recurrent,'checkpoint':str(path),'checkpoint_sha256':checksum})
    root.mkdir(parents=True,exist_ok=False)
    g = groups()
    plan = {'registered_utc':datetime.now(timezone.utc).isoformat(),'actors':actors,
            'budgets':[64,256],'max_operations':3,'support_max_tolerance':1e-7,'query_max_tolerance':1e-5,
            'families':{name:len(tasks) for name,tasks in g.items()},'coordinate_seed_rule':[29001,'original_training_seed','family_index','task_index'],
            'source_sha256':{str(p):sha(p) for p in Path('phase2').glob('*.py')},
            'parent_metrics_sha256':sha(PARENT/'metrics.json'),'historical_source_checks':source_audit,
            'shortcut_audit':str(AUDIT),'shortcut_audit_sha256':sha(AUDIT),
            'after_study':str(AFTER),
            'hypothesis':'Do frozen operation/operand priors improve bounded native search beyond uniform or residual ordering on the unchanged H1 task families?',
            'controls':'Same free-register grammar through three operations, support/query coordinates and primitive-call budgets. Every appended candidate costs one native operation, including unselected children. Recurrent and state-only checkpoints stay frozen. Native controls are run once per coordinate seed and not recounted as new independent samples for each neural policy.',
            'stop':'First support max-error<=1e-7 triggers independent query evaluation once and ends the search even if query fails. Budget exhaustion produces no program. No target program or query values enter search/prior ranking.',
            'scope':'Software search and support stopping are provided, replacing learned STOP/UNDO for this separately labeled guidance study. No new model architecture, weight update or autonomous repair-learning claim. Conditioning neural heads on the four append actions discards STOP/UNDO mass explicitly.',
            'limitations':'Two nested budgets share a single search prefix; they are not independent trials. Primitive-call budgets match, neural inference/comparisons/time do not. Long4/6 targets can exceed the three-operation grammar. Balanced semantic shortcuts are retained and stratified using the original bounded audit. All case histories are preserved.'}
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for name in plan['source_sha256']:
            archive.add(name,arcname=name)
    print(json.dumps({'actors':len(actors),'tasks_per_actor':sum(map(len,g.values())),
                      'budgets':plan['budgets'],'new_training':False}),flush=True)


def checked(root):
    plan = json.loads((root/'plan.json').read_text())
    for name,checksum in plan['source_sha256'].items():
        if sha(name) != checksum:
            raise ValueError('Registered search source changed: ' + name)
    if sha(PARENT/'metrics.json') != plan['parent_metrics_sha256'] or sha(AUDIT) != plan['shortcut_audit_sha256']:
        raise ValueError('Historical data/audit changed')
    return plan


def no_language_model():
    process = json.loads((AFTER/'process.json').read_text())
    ps = subprocess.run(['ps','-p',str(process['pid']),'-o','command='],capture_output=True,text=True)
    if ps.returncode == 0 and 'executable.morse_roles run' in ps.stdout:
        return False
    state = json.loads((AFTER/'status.json').read_text())
    if state['state'] != 'complete':
        raise RuntimeError('Language-model study stopped before completion; inspect before loading another model')
    return True


def load(actor):
    import mlx.core as mx
    from phase2.adaptive import AdaptiveController
    if sha(actor['checkpoint']) != actor['checkpoint_sha256']:
        raise ValueError('Frozen weights changed')
    mx.set_memory_limit(512*1024**2)
    mx.set_cache_limit(64*1024**2)
    model = AdaptiveController(actor['recurrent'])
    model.load_weights(actor['checkpoint'])
    mx.eval(model.parameters())
    return model


def smoke(root):
    import mlx.core as mx
    from phase2.guided_search import NeuralPrior, canonical_probabilities
    plan = checked(root)
    if not no_language_model():
        raise RuntimeError('Wait until the existing model process exits')
    results = []
    for actor in [a for a in plan['actors'] if a['method']=='neural' and a['seed']==101]:
        model = load(actor)
        support,_ = coordinates(101,0,0)
        from phase2.control_env import ComputationState
        state = ComputationState(support,execute(groups()['iid'][0],support),'free')
        hidden = None
        delta = []
        for step in range(2):
            p,m,s = [mx.array(x[None,None,...]) for x in state.observation()]
            encoded,registers = model.encode(p,m,s,hidden)
            op = np.array(mx.softmax(model.actions(encoded)[0,0,:4]));n=len(state.registers)
            left = np.zeros((4,n));right=np.zeros((2,n,n))
            for a in range(4):
                aa=mx.array([[a]],dtype=mx.int32);valid=m[...,7]>0
                left[a]=np.array(mx.softmax(model.left_logits(encoded,registers,aa,valid),axis=-1))[0,0,:n]
                if a<2:
                    for l in range(n):
                        ll=mx.array([[l]],dtype=mx.int32)
                        right[a,l]=np.array(mx.softmax(model.right_logits(encoded,registers,aa,ll,valid),axis=-1))[0,0,:n]
            expected=canonical_probabilities(op,left,right)
            actual,new_hidden=NeuralPrior(model).score(state,hidden)
            error=max(abs(actual[k]-expected[k]) for k in expected);delta.append(error)
            if error>1e-6:raise ValueError('Batched prior differs from independent serial heads')
            hidden=new_hidden
            state.act(0,0,1)
        results.append({'actor':actor['id'],'maximum_probability_delta':max(delta),'passed':True})
        del model,encoded,registers,hidden,new_hidden
        gc.collect();mx.clear_cache()
    save(root/'neural-smoke.json',{'results':results,'scope':'One fixed checkpoint per architecture, training-task coordinates only, no training or capability claim. Compare normalized batched priors with independent serial head evaluations.'})


def evaluate(root, actor):
    from phase2.guided_search import NeuralPrior
    plan = checked(root)
    target = root/actor['id']
    if (target/'complete.json').exists():
        return
    target.mkdir(exist_ok=False)
    model = None
    prior = None
    if actor['method']=='neural':
        if not no_language_model():
            raise RuntimeError('Another model study remains live')
        model=load(actor);prior=NeuralPrior(model)
    audit=json.loads(AUDIT.read_text())['split_audit']['free']
    shortcuts={tuple(map(tuple,row['nodes'])):bool(row['syntactically_train_allowed_equivalents']['count'])
               for row in audit['balanced']['cases']}
    count=0
    with (target/'candidates.jsonl').open('x') as stream:
        for family_index,(family,tasks) in enumerate(groups().items()):
            for index,nodes in enumerate(tasks):
                support,query=coordinates(actor['seed'],family_index,index)
                desired=execute(nodes,support)
                def trace(row):
                    stream.write(json.dumps({'family':family,'task_index':index,**row})+'\n')
                start=time.perf_counter()
                result=search(support,desired,actor['method'],prior=prior,budgets=tuple(plan['budgets']),
                              depth=plan['max_operations'],tolerance=plan['support_max_tolerance'],trace=trace)
                result.update(family=family,task_index=index,target_nodes=nodes,
                              bounded_training_grammar_shortcut=shortcuts.get(tuple(nodes)),
                              elapsed_seconds=time.perf_counter()-start)
                queries={}
                for budget,row in result['budgets'].items():
                    metric=None
                    if row['support_match']:
                        key=(tuple(map(tuple,row['nodes'])),row['output_register'])
                        if key not in queries:
                            error=execute(nodes,query)-execute(key[0],query,key[1])
                            queries[key]={'max_absolute_error':float(np.max(np.abs(error))),
                                          'rmse':float(np.sqrt(np.mean(error**2)))}
                        metric=queries[key]
                    row['query']=metric
                    row['query_success']=metric is not None and metric['max_absolute_error']<=plan['query_max_tolerance']
                    row['selected_independent_join']=independent_join(row['nodes']) if row['nodes'] is not None else None
                if len(queries)>1:raise ValueError('Search queried after a failed support-selected program')
                result['independent_query_programs']=len(queries)
                save(target/f'{family}-{index}.json',result)
                count+=1
    save(target/'complete.json',{'cases':count,'actor':actor,'scope':plan['scope']})
    if model is not None:
        del prior,model
        import mlx.core as mx
        gc.collect();mx.clear_cache()


def run(root, native_only=False):
    root=Path(root);plan=checked(root)
    if not native_only and not (root/'neural-smoke.json').exists():
        raise RuntimeError('Complete the independently evaluated serial/batched prior smoke check first')
    actor = None
    try:
        for actor in plan['actors']:
            if native_only and actor['method']=='neural':continue
            save(root/'status.json',{'state':'running_native' if actor['method']!='neural' else 'running_neural','actor':actor['id']})
            evaluate(root,actor)
    except Exception as error:
        save(root/'status.json',{'state':'stopped_for_inspection','actor':actor['id'] if actor else None,
                                'error':type(error).__name__+': '+str(error),
                                'scope':'Preserve partial traces. No automatic retries or model resampling.'})
        raise
    if native_only:
        save(root/'status.json',{'state':'native_controls_complete_neural_pending'})
    else:
        summarize(root)


def summarize(root):
    root=Path(root);plan=checked(root);rows=[]
    for actor in plan['actors']:
        directory=root/actor['id'];complete=json.loads((directory/'complete.json').read_text());counts={}
        if complete['cases']!=sum(plan['families'].values()):raise ValueError('Incomplete actor')
        for family,size in plan['families'].items():
            for budget in plan['budgets']:
                cases=[json.loads((directory/f'{family}-{i}.json').read_text()) for i in range(size)]
                counts[family+'/'+str(budget)]={'cases':size,'successes':sum(c['budgets'][str(budget)]['query_success'] for c in cases),
                    'support_matches':sum(c['budgets'][str(budget)]['support_match'] for c in cases),
                    'native_calls':sum(c['budgets'][str(budget)]['native_primitive_calls'] for c in cases),
                    'neural_encodes':sum(c['budgets'][str(budget)]['neural_state_encodes'] for c in cases),
                    'balanced_no_shortcut_cases':sum(c['bounded_training_grammar_shortcut'] is False for c in cases),
                    'balanced_no_shortcut_successes':sum(c['bounded_training_grammar_shortcut'] is False and c['budgets'][str(budget)]['query_success'] for c in cases)}
        rows.append({'actor':actor,'groups':counts})
    save(root/'comparison.json',{'complete':True,'rows':rows,'scope':plan['scope'],'limitations':plan['limitations'],'plan_sha256':sha(root/'plan.json')})
    save(root/'status.json',{'state':'complete'})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['prepare','native','smoke','run','summarize'])
    parser.add_argument('--root',type=Path,required=True)
    args=parser.parse_args()
    if args.action=='native':run(args.root,True)
    else:{'prepare':prepare,'smoke':smoke,'run':run,'summarize':summarize}[args.action](args.root)
