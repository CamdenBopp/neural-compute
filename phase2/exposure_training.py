"""Matched-update context curriculum study; historical H1 files stay intact."""
import argparse
from datetime import datetime, timezone
import gc
import gzip
import json
from pathlib import Path
import tarfile
import time
import numpy as np

from phase2 import search_experiment as base
from phase2.control_tasks import task_splits, fingerprint
from phase2.exposure_data import collect_trace, CURRICULA, TRACE_LENGTH


def batch(model, curriculum, splits, seed, update, size, journal):
    from phase2.adaptive import choose_action
    from phase2.control_env import MAX_REGISTERS,OBSERVATION_FEATURES,META_FEATURES,SUMMARY_FEATURES
    arrays=[np.zeros((size,TRACE_LENGTH,MAX_REGISTERS,16,OBSERVATION_FEATURES),np.float32),
            np.zeros((size,TRACE_LENGTH,MAX_REGISTERS,META_FEATURES),np.float32),
            np.zeros((size,TRACE_LENGTH,SUMMARY_FEATURES),np.float32)]
    arrays += [np.zeros((size,TRACE_LENGTH),np.int32) for _ in range(3)]
    arrays += [np.zeros((size,TRACE_LENGTH),np.float32) for _ in range(3)]
    totals={}
    for episode in range(size):
        rng=np.random.default_rng(np.random.SeedSequence([seed,update,episode]))
        task_index=int(rng.integers(len(splits['training'])))
        nodes=splits['training'][task_index];points=rng.uniform(-.75,.75,(16,2))
        observations,labels,receipt=collect_trace(nodes,points,splits['held_semantic_ids'],rng,curriculum,
                                                lambda state,hidden:choose_action(model,state,hidden))
        for index,((p,m,s),(a,l,r)) in enumerate(zip(observations,labels)):
            arrays[0][episode,index]=p;arrays[1][episode,index]=m;arrays[2][episode,index]=s
            arrays[3][episode,index]=a;arrays[4][episode,index]=l;arrays[5][episode,index]=r
            arrays[6][episode,index]=1;arrays[7][episode,index]=a<4 or a==5;arrays[8][episode,index]=a<2
        for name,value in receipt['statistics'].items():
            totals[name]=max(totals.get(name,0),value) if name=='max_computed_depth' else totals.get(name,0)+value
        totals['terminated_episodes']=totals.get('terminated_episodes',0)+int(receipt['terminated'])
        totals['exhausted_episodes']=totals.get('exhausted_episodes',0)+int(receipt['budget_exhausted'])
        journal.write(json.dumps({'update':update,'episode':episode,'coordinate_seed':[seed,update,episode],
                                  'task_index':task_index,'target_nodes':nodes,**receipt})+'\n')
    return arrays,totals


def train(model, curriculum, splits, seed, steps, directory, size=16):
    import mlx.core as mx
    import mlx.nn as nn
    import mlx.optimizers as optim
    optimizer=optim.Adam(learning_rate=.001)
    def loss_fn(model,p,m,s,a,l,r,active,lm,rm):
        al,ll,rl=model(p,m,s,a,l)
        weights=active*mx.where(a==5,2.,1.)
        return (mx.sum(nn.losses.cross_entropy(al,a)*weights)/mx.maximum(mx.sum(weights),1)+
                .5*mx.sum(nn.losses.cross_entropy(ll,l)*lm)/mx.maximum(mx.sum(lm),1)+
                .5*mx.sum(nn.losses.cross_entropy(rl,r)*rm)/mx.maximum(mx.sum(rm),1))
    value_grad=nn.value_and_grad(model,loss_fn);totals={};curve=[];start=time.perf_counter()
    with gzip.open(directory/'training-trajectories.jsonl.gz','xt',encoding='utf-8') as journal:
        for update in range(steps):
            data,stats=batch(model,curriculum,splits,seed,update,size,journal)
            loss,grad=value_grad(model,*[mx.array(v) for v in data]);optimizer.update(model,grad)
            mx.eval(model.parameters(),optimizer.state,loss)
            for name,value in stats.items():
                totals[name]=max(totals.get(name,0),value) if name=='max_computed_depth' else totals.get(name,0)+value
            if update%200==0 or update==steps-1:
                row={'update':update,'loss':float(loss.item()),'seconds':time.perf_counter()-start}
                curve.append(row);base.save(directory/'progress.json',row)
                print(json.dumps({'actor':directory.name,**row}),flush=True)
    return {'seconds':time.perf_counter()-start,'updates':steps,'episodes':steps*size,
            'statistics':totals,'loss_curve':curve,'optimizer':'Adam .001',
            'scope':'Updates, task episodes, input coordinates, shape and loss match. Active labels and collection cost vary and are counted. No claim of equal total FLOPs or expert information.'}


def prepare(root):
    root=Path(root)
    if not base.no_language_model():raise RuntimeError('Another model study is live')
    splits=task_splits('free');root.mkdir(parents=True,exist_ok=False)
    actors=[{'id':f'{curriculum}-{architecture}-{seed}','curriculum':curriculum,'seed':seed,
             'recurrent':architecture=='recurrent'} for seed in [101,202,303]
            for architecture in ['recurrent','state_only'] for curriculum in CURRICULA]
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'actors':actors,'updates':2000,'batch_size':16,
          'topology':'free','evaluation_modes':['learned_stop','no_revision','reset_memory','oracle_stop','supplied_length'],
          'families':{k:len(v) for k,v in base.groups().items()},
          'source_sha256':{str(p):base.sha(p) for p in Path('phase2').glob('*.py')},
          'training_targets':[[list(n) for n in nodes] for nodes in splits['training']],
          'held_semantic_ids':sorted(splits['held_semantic_ids']),
          'hypothesis':'Do strictly filtered current-policy contexts with supervised canonical corrections improve closed-loop computation relative to clean or legal random-corruption imitation?',
          'behavior':'Clean expert; original .35 per-append legal random corruption/recovery; or independent .5 expert/.5 current greedy policy selection at every observation with recurrent history updated each time. Strictly invalid/held-out proposals fall back to the expert, with proposal and rejection logged. Cap12 behavior actions; model STOP can end the training trajectory early.',
          'matching':'Same architecture/parameter count, initialization seed, training target draws, support points,2000Adam updates,batch16,padded12-observation tensors, loss and final checkpoint rule. Active labels, recovery events, rollout lengths and collection compute vary and are reported; not an equal-information or equal-total-compute comparison.',
          'evaluation':'Original214 free-register tasks, coordinate seed rule and all five evaluation modes. Learned-stop primary and no-revision control cannot use an external goal stopper. Held-out results never return to training or checkpoint selection. Final update only, all seeds retained.',
          'scope':'Controlled training-context intervention, no architectural redesign or new computational vocabulary. Native arithmetic, semantic filters and canonical corrections remain supplied. Corpus candidates rejected by semantic filters are not committed model observations; full proposals, cache probe counts and execution histories are preserved.',
          'limitations':'Expert correction prefers a canonical program and may undo alternate valid prefixes. On-policy training uses a50/50expert mixture rather than pure autonomous rollouts. Strict filters remove forbidden edges/independent joins/held semantics from training; long and no-shortcut families remain genuine extrapolation tests. An improvement alone cannot separate state distribution from changed active-label counts or extra collection compute.'}
    base.save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for name in plan['source_sha256']:archive.add(name,arcname=name)
    print(json.dumps({'actors':len(actors),'updates_each':2000,'episodes_each':32000}),flush=True)


def checked(root):
    plan=json.loads((root/'plan.json').read_text())
    for name,checksum in plan['source_sha256'].items():
        if base.sha(name)!=checksum:raise ValueError('Registered training source changed: '+name)
    splits=task_splits('free')
    assert plan['held_semantic_ids']==sorted(splits['held_semantic_ids'])
    assert plan['training_targets']==[[list(n) for n in nodes] for nodes in splits['training']]
    return plan


def run(root):
    root=Path(root);plan=checked(root);actor=None
    try:
        import mlx.core as mx
        from mlx.utils import tree_flatten
        from phase2.adaptive import AdaptiveController
        from phase2.control_experiment import evaluate
        mx.set_memory_limit(768*1024**2);mx.set_cache_limit(128*1024**2)
        for actor in plan['actors']:
            directory=root/actor['id']
            if (directory/'complete.json').exists():continue
            directory.mkdir(exist_ok=False)
            if not base.no_language_model():raise RuntimeError('Language model is live')
            base.save(root/'status.json',{'state':'training','actor':actor['id']})
            splits=task_splits('free');fingerprint.cache_clear();mx.random.seed(actor['seed'])
            model=AdaptiveController(actor['recurrent'])
            assert sum(v.size for _,v in tree_flatten(model.parameters()))==67687
            mx.eval(model.parameters());model.save_weights(str(directory/'initial.safetensors'))
            base.save(directory/'initialization.json',{'sha256':base.sha(directory/'initial.safetensors'),
                                                      'actor':actor,'recorded_before_updates':True})
            training=train(model,actor['curriculum'],splits,actor['seed'],plan['updates'],directory,plan['batch_size'])
            base.save(directory/'training.json',training)
            model.save_weights(str(directory/'final.safetensors'))
            base.save(root/'status.json',{'state':'evaluation','actor':actor['id']})
            evaluation=evaluate(model,splits,'free',actor['seed'])
            base.save(directory/'complete.json',{'actor':actor,'training':training,'evaluation':evaluation,
                                                'checkpoint_sha256':base.sha(directory/'final.safetensors'),
                                                'peak_mlx_bytes':int(mx.get_peak_memory())})
            del model;gc.collect();mx.clear_cache()
        base.save(root/'status.json',{'state':'complete','scope':'All raw seed metrics retained; aggregate audit/report still required.'})
    except Exception as error:
        base.save(root/'status.json',{'state':'stopped_for_inspection','actor':actor['id'] if actor else None,
                                     'error':type(error).__name__+': '+str(error),'scope':'No automatic restart or partial-checkpoint selection.'})
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run'])
    parser.add_argument('--root',type=Path,required=True);args=parser.parse_args()
    {'prepare':prepare,'run':run}[args.action](args.root)
