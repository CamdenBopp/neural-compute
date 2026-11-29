"""Post-hoc attribution controls for the frozen-prior search result."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import gc
import json
from pathlib import Path
import tarfile
import time
import numpy as np

from phase2.control_tasks import execute, independent_join
from phase2.guided_search import actions, search, NeuralPrior
from phase2 import search_experiment as parent

PARENT = Path('artifacts/phase2/guided_search/frozen-1')


class FrequencyPrior:
    """Position-conditioned joint action counts from canonical training targets.

    Receives register count only; never reads values, desired outputs or history.
    One pseudocount per legal canonical action is fixed before evaluation.
    """
    def __init__(self, training):
        self.counts = {}
        self.calls = 0
        self.encodes = 0  # No neural encoder is evaluated by this control.
        for program in training:
            for position, action in enumerate(program):
                self.counts.setdefault(position + 2, Counter())[tuple(action)] += 1

    def score(self, state, hidden):
        legal = actions(len(state.registers))
        counts = self.counts.get(len(state.registers), {})
        weights = {a:float(1 + counts.get(a, 0)) for a in legal}
        total = sum(weights.values())
        self.calls += 1
        return {a:w / total for a,w in weights.items()}, None

    def inventory(self):
        return {str(n):[{'action':list(a),'count':count} for a,count in sorted(c.items())]
                for n,c in sorted(self.counts.items())}


def prepare(root):
    root=Path(root)
    original=parent.checked(PARENT)
    if not json.loads((PARENT/'comparison.json').read_text())['complete']:
        raise ValueError('Finish the original cohort before attribution controls')
    actors=[]
    for seed in [101,202,303]:
        actors.append({'id':f'frequency-{seed}','method':'frequency','seed':seed})
        for recurrent in [True,False]:
            actors.append({'id':('random_recurrent-' if recurrent else 'random_state_only-')+str(seed),
                           'method':'random','seed':seed,'initialization_seed':seed,'recurrent':recurrent})
    root.mkdir(parents=True,exist_ok=False)
    prior=FrequencyPrior(parent.groups()['iid'])
    parent.save(root/'frequency-counts.json',prior.inventory())
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'actors':actors,
          **{k:original[k] for k in ['budgets','max_operations','support_max_tolerance','query_max_tolerance','families','coordinate_seed_rule']},
          'parent_comparison_sha256':parent.sha(PARENT/'comparison.json'),
          'frequency_counts_sha256':parent.sha(root/'frequency-counts.json'),
          'source_sha256':{str(p):parent.sha(p) for p in Path('phase2').glob('*.py')},
          'hypotheses':['Does trained guidance outperform seed/architecture-matched untrained initialization?',
                        'Does it outperform a fixed training-only joint operation/register frequency prior?'],
          'frequency_rule':'All 110 canonical training programs, one count per append instruction, conditioned only on available register count; add one pseudocount to each legal canonical action. No support values, desired outputs, target identity or held-out labels enter this prior.',
          'random_rule':'Same 67687-parameter architectures initialized with original seed IDs using the current MLX runtime, no optimizer or labels. Save initial weights and hash before any task evaluation. Seed matching does not prove identity to unsaved historical initial weights across runtime versions.',
          'scope':'Post-hoc attribution controls, not a prospective replication of the original gain. Original trained/native outcomes are reused once, not regenerated. No retraining, new task families, architecture changes or budget tuning.',
          'limitations':'The frequency prior counts canonical training targets, not the entire stochastic corrupted-state training curriculum. This is one fixed heuristic, not an optimized grammar model. Seeds share task structures; budgets share prefixes. Search/stop/arithmetic remain supplied; long targets may exceed grammar. Equal primitive calls do not imply equal total computation.'}
    parent.save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for name in plan['source_sha256']:archive.add(name,arcname=name)
    print(json.dumps({'actors':len(actors),'cases_per_actor':214,'training_updates':0}),flush=True)


def checked(root):
    plan=json.loads((root/'plan.json').read_text())
    parent.checked(PARENT)
    if parent.sha(PARENT/'comparison.json')!=plan['parent_comparison_sha256']:
        raise ValueError('Original comparison changed')
    for name,checksum in plan['source_sha256'].items():
        if parent.sha(name)!=checksum:raise ValueError('Control implementation changed: '+name)
    if parent.sha(root/'frequency-counts.json')!=plan['frequency_counts_sha256']:
        raise ValueError('Registered frequency counts changed')
    return plan


def random_model(actor, directory):
    if not parent.no_language_model():raise RuntimeError('Language-model process remains live')
    import mlx.core as mx
    from phase2.adaptive import AdaptiveController
    mx.set_memory_limit(512*1024**2);mx.set_cache_limit(64*1024**2)
    mx.random.seed(actor['initialization_seed'])
    model=AdaptiveController(actor['recurrent']);mx.eval(model.parameters())
    checkpoint=directory/'initial.safetensors';model.save_weights(str(checkpoint))
    parent.save(directory/'initialization.json',{'actor':actor,'checkpoint_sha256':parent.sha(checkpoint),
                                               'training_updates':0,'recorded_before_task_evaluation':True})
    return model


def evaluate(root,actor):
    plan=checked(root);directory=root/actor['id']
    if (directory/'complete.json').exists():return
    directory.mkdir(exist_ok=False)
    model=None
    if actor['method']=='random':
        model=random_model(actor,directory);prior=NeuralPrior(model)
    else:
        prior=FrequencyPrior(parent.groups()['iid'])
        if prior.inventory()!=json.loads((root/'frequency-counts.json').read_text()):
            raise ValueError('Training-only counts differ')
    audit=json.loads(parent.AUDIT.read_text())['split_audit']['free']['balanced']['cases']
    shortcuts={tuple(map(tuple,c['nodes'])):bool(c['syntactically_train_allowed_equivalents']['count']) for c in audit}
    count=0
    with (directory/'candidates.jsonl').open('x') as stream:
        for family_index,(family,tasks) in enumerate(parent.groups().items()):
            for index,nodes in enumerate(tasks):
                support,query=parent.coordinates(actor['seed'],family_index,index)
                desired=execute(nodes,support)
                def trace(row):stream.write(json.dumps({'family':family,'task_index':index,**row})+'\n')
                start=time.perf_counter();calls_before=getattr(prior,'calls',prior.encodes)
                result=search(support,desired,'neural',prior=prior,budgets=tuple(plan['budgets']),
                              depth=plan['max_operations'],tolerance=plan['support_max_tolerance'],trace=trace)
                result.update(family=family,task_index=index,target_nodes=nodes,prior_kind=actor['method'],
                              prior_score_calls=getattr(prior,'calls',prior.encodes)-calls_before,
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
                if len(queries)>1:raise ValueError('Query-triggered retry')
                result['independent_query_programs']=len(queries)
                parent.save(directory/f'{family}-{index}.json',result);count+=1
    parent.save(directory/'complete.json',{'cases':count,'actor':actor,'scope':plan['scope']})
    if model is not None:
        del prior,model
        import mlx.core as mx
        gc.collect();mx.clear_cache()


def summarize(root):
    plan=checked(root);rows=[]
    for actor in plan['actors']:
        directory=root/actor['id'];complete=json.loads((directory/'complete.json').read_text())
        assert complete['cases']==sum(plan['families'].values())
        counts={}
        for family,size in plan['families'].items():
            cases=[json.loads((directory/f'{family}-{i}.json').read_text()) for i in range(size)]
            for budget in plan['budgets']:
                counts[family+'/'+str(budget)]={'cases':size,
                    'successes':sum(c['budgets'][str(budget)]['query_success'] for c in cases),
                    'balanced_no_shortcut_cases':sum(c['bounded_training_grammar_shortcut'] is False for c in cases),
                    'balanced_no_shortcut_successes':sum(c['bounded_training_grammar_shortcut'] is False and c['budgets'][str(budget)]['query_success'] for c in cases)}
        rows.append({'actor':actor,'groups':counts})
    parent.save(root/'comparison.json',{'complete':True,'rows':rows,'original_comparison':str(PARENT/'comparison.json'),
                                       'scope':plan['scope'],'limitations':plan['limitations']})


def run(root):
    root=Path(root);plan=checked(root);actor=None
    try:
        for actor in plan['actors']:
            parent.save(root/'status.json',{'state':'running','actor':actor['id']})
            evaluate(root,actor)
        summarize(root);parent.save(root/'status.json',{'state':'complete'})
    except Exception as error:
        parent.save(root/'status.json',{'state':'stopped_for_inspection','actor':actor['id'] if actor else None,
                                       'error':type(error).__name__+': '+str(error),'scope':'No automatic retries; preserve partial histories.'})
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run','summarize'])
    parser.add_argument('--root',type=Path,required=True);args=parser.parse_args()
    {'prepare':prepare,'run':run,'summarize':summarize}[args.action](args.root)
