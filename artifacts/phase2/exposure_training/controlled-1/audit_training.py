"""Independent read-only arithmetic/label replay of a completed training actor."""
import argparse
from functools import lru_cache
import gzip
import hashlib
import json
from pathlib import Path
import numpy as np
from phase2.exposure_training import checked

ROOT=Path('artifacts/phase2/exposure_training/controlled-1')
PROBES=np.random.default_rng(1720).uniform(-.75,.75,(256,2))
FORBIDDEN={(0,3),(1,2),(2,1),(3,0)}

def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def canonical(action):
    op,left,right=action
    if op<2:left,right=sorted((left,right))
    else:right=0
    return [op,left,right]

def append(registers,action):
    op,left,right=action
    assert 0<=left<len(registers) and 0<=right<len(registers)
    a,b=registers[left],registers[right]
    if op==0:value=(a+b)/2
    elif op==1:value=a*b
    elif op==2:value=np.sin(np.pi*a)
    elif op==3:value=np.exp(-3*(a+1))
    else:raise AssertionError('Not an append instruction')
    registers.append(value)

def values(nodes,points):
    registers=[points[:,0],points[:,1]]
    for node in nodes:append(registers,node)
    return registers

@lru_cache(maxsize=None)
def structural_semantics(nodes):
    if len(nodes)>3:return False,None
    def parents(index):
        if index<2:return set()
        node=nodes[index-2];ps=node[1:] if node[0]<2 else node[1:2]
        return {index}|set().union(*(parents(i) for i in ps))
    for index,(op,left,right) in enumerate(nodes):
        assert 0<=op<4 and 0<=left<index+2 and 0<=right<index+2
        assert (left<=right if op<2 else right==0)
        ps=(left,right) if op<2 else (left,)
        if any(p>=2 and (nodes[p-2][0],op) in FORBIDDEN for p in ps):return False,None
        if op<2 and left>=2 and right>=2 and left!=right:
            if left not in parents(right) and right not in parents(left):return False,None
    digest=hashlib.sha256(np.round(values(nodes,PROBES)[-1 if nodes else 0],9).tobytes()).hexdigest()
    return True,digest

def allowed(nodes,held):
    structural,digest=structural_semantics(tuple(map(tuple,nodes)))
    return structural and digest not in held

def expert(nodes,registers,target,desired):
    errors=[float(np.mean((r-desired)**2)) for r in registers];best=int(np.argmin(errors))
    if errors[best]<1e-12:return [5,best,0]
    if len(nodes)>len(target) or nodes!=target[:len(nodes)] or len(nodes)==len(target):return [4,0,0]
    return target[len(nodes)]

def audit(actor_id):
    plan=checked(ROOT);actor=next(a for a in plan['actors'] if a['id']==actor_id)
    directory=ROOT/actor_id;complete=read(directory/'complete.json')
    assert complete['checkpoint_sha256']==sha(directory/'final.safetensors')
    assert read(directory/'initialization.json')['sha256']==sha(directory/'initial.safetensors')
    held=set(plan['held_semantic_ids']);totals={};episodes=0;commits=0;labels=0;rejections=0
    journal=directory/'training-trajectories.jsonl.gz'
    with gzip.open(journal,'rt') as stream:
        for line in stream:
            record=json.loads(line);update,episode=divmod(episodes,plan['batch_size'])
            assert [record['update'],record['episode']]==[update,episode]
            assert record['coordinate_seed']==[actor['seed'],update,episode]
            rng=np.random.default_rng(np.random.SeedSequence(record['coordinate_seed']))
            task=int(rng.integers(len(plan['training_targets'])))
            assert record['task_index']==task
            target=plan['training_targets'][task];assert record['target_nodes']==target
            points=rng.uniform(-.75,.75,(16,2));desired=values(target,points)[-1]
            registers=[points[:,0],points[:,1]];nodes=[];steps=0;stopped=False
            local_labels=[];native=0;undos=0;depth=0;last_label=None;pending=None
            for event in record['events']:
                assert not stopped
                if event['kind']=='label':
                    assert event['nodes']==nodes and event['step']==steps
                    expected=expert(nodes,registers,target,desired)
                    assert event['action']==expected
                    last_label=expected;local_labels.append(expected);depth=max(depth,len(nodes))
                elif event['kind']=='proposal':
                    assert actor['curriculum']=='on_policy' and event['nodes']==nodes
                    if event['policy_selected']:
                        proposed=event['action'];valid=proposed is not None
                        if valid:
                            op,left,right=proposed
                            valid=0<=op<6 and (op!=4 or bool(nodes))
                            if valid and op<4:
                                valid=(len(nodes)<3 and 0<=left<len(registers) and 0<=right<len(registers)
                                       and allowed(nodes+[canonical(proposed)],held))
                            if valid and op==5:valid=0<=left<len(registers)
                        assert bool(event['rejection'])==(not valid)
                        pending=(proposed if valid else last_label,'policy' if valid else 'expert')
                    else:
                        assert event['rejection'] is None;pending=(last_label,'expert')
                    rejections+=bool(event['rejection'])
                elif event['kind']=='commit':
                    assert event['before']==nodes
                    action=event['action'];op,left,right=action
                    if actor['curriculum']=='on_policy':
                        assert pending==(action,event['source']);pending=None
                    if op<4:
                        append(registers,action);nodes=nodes+[canonical(action)];native+=1
                    elif op==4:
                        assert nodes;nodes=nodes[:-1];registers.pop();undos+=1
                    else:
                        assert op==5 and 0<=left<len(registers);stopped=True
                    steps+=1;commits+=1
                    assert event['after']==nodes and allowed(nodes,held)
                else:raise AssertionError('Unknown trajectory event')
            stats=record['statistics']
            assert 0<len(local_labels)<=12 and steps<=12
            assert stats['states']==len(local_labels) and stats['native_commits']==native
            assert stats['undo_commits']==undos and stats['max_computed_depth']==depth
            assert stats['stop_labels']==sum(a[0]==5 for a in local_labels)
            assert stats['undo_labels']==sum(a[0]==4 for a in local_labels)
            assert record['terminated']==stopped and record['budget_exhausted']==(not stopped)
            if not stopped:assert steps==12
            for name,value in stats.items():
                totals[name]=max(totals.get(name,0),value) if name=='max_computed_depth' else totals.get(name,0)+value
            totals['terminated_episodes']=totals.get('terminated_episodes',0)+int(stopped)
            totals['exhausted_episodes']=totals.get('exhausted_episodes',0)+int(not stopped)
            labels+=len(local_labels);episodes+=1
    assert episodes==plan['updates']*plan['batch_size']==complete['training']['episodes']
    assert totals==complete['training']['statistics']
    result={'passed':True,'actor':actor,'episodes':episodes,'replayed_label_states':labels,
            'replayed_commits':commits,'rejected_policy_choices':rejections,
            'journal_sha256':sha(journal),'complete_sha256':sha(directory/'complete.json'),
            'scope':'Independent NumPy replay of every committed training state, canonical label and strict semantic/structural boundary. Validates recorded behavior and totals, not unsaved per-update neural logits or final capability.'}
    output=ROOT/'training-audits';output.mkdir(exist_ok=True)
    (output/(actor_id+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('actors',nargs='+');args=parser.parse_args()
    for name in args.actors:audit(name)
