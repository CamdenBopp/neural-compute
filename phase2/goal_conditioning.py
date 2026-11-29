"""Scramble only the neural prior's goal; native search keeps the real task."""
import argparse
import copy
from datetime import datetime, timezone
import gc
import json
from pathlib import Path
import tarfile
import time
import numpy as np

from phase2 import prior_controls as controls
from phase2 import search_experiment as base
from phase2.control_tasks import execute, independent_join
from phase2.guided_search import NeuralPrior, search

FROZEN=controls.PARENT
ATTRIBUTION=Path('artifacts/phase2/guided_search/attribution-1')


def permutation(seed, family_index, task_index, samples=16):
    if samples<2:raise ValueError('Need at least two support values')
    rng=np.random.default_rng(np.random.SeedSequence([59001,seed,family_index,task_index]))
    order=rng.permutation(samples)
    result=np.empty(samples,dtype=int)
    result[order]=np.roll(order,-1)
    return result


class ScrambledGoal:
    def __init__(self, prior, order):
        self.prior=prior
        self.order=np.asarray(order,dtype=int)
        if sorted(self.order.tolist())!=list(range(len(self.order))) or np.any(self.order==np.arange(len(self.order))):
            raise ValueError('Requires a derangement of support indices')

    @property
    def encodes(self):return self.prior.encodes

    def score(self, state, hidden):
        if len(state.desired)!=len(self.order):raise ValueError('Support size changed')
        view=copy.copy(state)
        view.desired=state.desired[self.order]
        return self.prior.score(view,hidden)


def prepare(root):
    root=Path(root);original=base.checked(FROZEN);control=controls.checked(ATTRIBUTION)
    assert json.loads((ATTRIBUTION/'comparison.json').read_text())['complete']
    actors=[]
    for seed in [101,202,303]:
        for trained in [True,False]:
            for recurrent in [True,False]:
                name='recurrent' if recurrent else 'state_only'
                actor_id=(name if trained else 'random_'+name)+'-'+str(seed)
                parent_root=FROZEN if trained else ATTRIBUTION
                if trained:
                    old=next(a for a in original['actors'] if a['id']==actor_id)
                    checkpoint=Path(old['checkpoint']);checksum=old['checkpoint_sha256']
                else:
                    checkpoint=parent_root/actor_id/'initial.safetensors'
                    checksum=json.loads((parent_root/actor_id/'initialization.json').read_text())['checkpoint_sha256']
                assert base.sha(checkpoint)==checksum
                actors.append({'id':actor_id,'method':'neural','seed':seed,'trained':trained,'recurrent':recurrent,
                               'checkpoint':str(checkpoint),'checkpoint_sha256':checksum,
                               'correct_goal_directory':str(parent_root/actor_id)})
    root.mkdir(parents=True,exist_ok=False)
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'actors':actors,
          **{k:original[k] for k in ['budgets','max_operations','support_max_tolerance','query_max_tolerance','families','coordinate_seed_rule']},
          'source_sha256':{str(p):base.sha(p) for p in Path('phase2').glob('*.py')},
          'parent_comparisons':{str(r/'comparison.json'):base.sha(r/'comparison.json') for r in [FROZEN,ATTRIBUTION]},
          'intervention':'SeedSequence[59001,coordinate_seed,family_index,task_index] selects one random cycle over16 indices, moving each index. The prior sees desired[permutation]; values, coordinates, registers, instruction history and action space stay unchanged. Same permutation across trained/random and recurrent/state-only counterparts. All native residuals, acceptance, stopping and independent queries use the real desired outputs.',
          'hypothesis':'Does trained guidance depend on the alignment between desired values and input coordinates, beyond corresponding sensitivity of random-weight models?',
          'scope':'Post-hoc mechanistic diagnostic of frozen weights. Correct-goal outcomes reused once from frozen-1/attribution-1. No new training, model, task family, retry, selected permutation, native goal corruption or query feedback.',
          'limitations':'Scrambling preserves the goal marginal distribution but changes its joint relation to coordinates and creates out-of-distribution observations. A score decrease shows sensitivity, not general planning; absence of a decrease does not prove every goal feature irrelevant. Random controls share architecture and task structures. Budgets share prefixes; primitive-call equality excludes neural cost. Prior recurrence follows its counterfactual observations.'}
    base.save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for name in plan['source_sha256']:archive.add(name,arcname=name)
    print(json.dumps({'actors':len(actors),'cases_per_actor':214,'new_training':False}),flush=True)


def checked(root):
    plan=json.loads((root/'plan.json').read_text())
    controls.checked(ATTRIBUTION)
    for name,checksum in {**plan['source_sha256'],**plan['parent_comparisons']}.items():
        if base.sha(name)!=checksum:raise ValueError('Registered source/data changed: '+name)
    return plan


def evaluate(root,actor):
    plan=checked(root);directory=root/actor['id']
    if (directory/'complete.json').exists():return
    directory.mkdir(exist_ok=False)
    if not base.no_language_model():raise RuntimeError('Language-model process still live')
    model=base.load(actor);native_prior=NeuralPrior(model)
    audit=json.loads(base.AUDIT.read_text())['split_audit']['free']['balanced']['cases']
    shortcuts={tuple(map(tuple,c['nodes'])):bool(c['syntactically_train_allowed_equivalents']['count']) for c in audit}
    count=0
    with (directory/'candidates.jsonl').open('x') as stream:
        for family_index,(family,tasks) in enumerate(base.groups().items()):
            for index,nodes in enumerate(tasks):
                support,query=base.coordinates(actor['seed'],family_index,index)
                desired=execute(nodes,support);order=permutation(actor['seed'],family_index,index)
                prior=ScrambledGoal(native_prior,order)
                def trace(row):stream.write(json.dumps({'family':family,'task_index':index,**row})+'\n')
                start=time.perf_counter()
                result=search(support,desired,'neural',prior=prior,budgets=tuple(plan['budgets']),
                              depth=plan['max_operations'],tolerance=plan['support_max_tolerance'],trace=trace)
                result.update(family=family,task_index=index,target_nodes=nodes,
                              prior_goal_permutation=order.tolist(),
                              permuted_goal_max_difference=float(np.max(np.abs(desired-desired[order]))),
                              bounded_training_grammar_shortcut=shortcuts.get(tuple(nodes)),
                              elapsed_seconds=time.perf_counter()-start)
                queries={}
                for row in result['budgets'].values():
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
                assert len(queries)<=1
                result['independent_query_programs']=len(queries)
                base.save(directory/f'{family}-{index}.json',result);count+=1
    base.save(directory/'complete.json',{'cases':count,'actor':actor,'scope':plan['scope']})
    del prior,native_prior,model
    import mlx.core as mx
    gc.collect();mx.clear_cache()


def summarize(root):
    plan=checked(root);rows=[]
    for actor in plan['actors']:
        directory=root/actor['id'];assert json.loads((directory/'complete.json').read_text())['cases']==214
        groups={}
        for family,size in plan['families'].items():
            cases=[json.loads((directory/f'{family}-{i}.json').read_text()) for i in range(size)]
            correct=[json.loads((Path(actor['correct_goal_directory'])/f'{family}-{i}.json').read_text()) for i in range(size)]
            for budget in plan['budgets']:
                pair={'both':0,'correct_only':0,'scrambled_only':0,'neither':0}
                for index,(case,original) in enumerate(zip(cases,correct)):
                    assert case['target_nodes']==original['target_nodes']
                    assert case['prior_goal_permutation']==permutation(actor['seed'],list(plan['families']).index(family),index).tolist()
                    a=original['budgets'][str(budget)]['query_success'];b=case['budgets'][str(budget)]['query_success']
                    pair['both' if a and b else 'correct_only' if a else 'scrambled_only' if b else 'neither']+=1
                groups[family+'/'+str(budget)]={'cases':size,**pair,
                    'scrambled_successes':pair['both']+pair['scrambled_only'],
                    'correct_successes':pair['both']+pair['correct_only'],
                    'balanced_no_shortcut_cases':sum(c['bounded_training_grammar_shortcut'] is False for c in cases),
                    'balanced_no_shortcut_scrambled_successes':sum(c['bounded_training_grammar_shortcut'] is False and c['budgets'][str(budget)]['query_success'] for c in cases)}
        rows.append({'actor':actor,'groups':groups})
    base.save(root/'comparison.json',{'complete':True,'rows':rows,'scope':plan['scope'],'limitations':plan['limitations']})


def run(root):
    root=Path(root);plan=checked(root);actor=None
    try:
        for actor in plan['actors']:
            base.save(root/'status.json',{'state':'running','actor':actor['id']});evaluate(root,actor)
        summarize(root);base.save(root/'status.json',{'state':'complete'})
    except Exception as error:
        base.save(root/'status.json',{'state':'stopped_for_inspection','actor':actor['id'] if actor else None,
                                     'error':type(error).__name__+': '+str(error),'scope':'Preserve partial actions; no automatic retries.'})
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run','summarize'])
    parser.add_argument('--root',type=Path,required=True);args=parser.parse_args()
    {'prepare':prepare,'run':run,'summarize':summarize}[args.action](args.root)
