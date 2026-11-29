"""Read-only replay of every candidate from all twelve actors."""
import hashlib
import json
from pathlib import Path
import numpy as np
from phase2.goal_conditioning import checked
from phase2.search_experiment import coordinates

root=Path('artifacts/phase2/guided_search/conditioning-1')
plan=checked(root)
assert json.loads((root/'status.json').read_text())['state']=='complete'

def read(path):
    return json.loads(path.read_text())

def replay(nodes, points, output=None):
    registers=[points[:,0],points[:,1]]
    for op,left,right in nodes:
        assert 0<=op<4 and 0<=left<len(registers) and 0<=right<len(registers)
        a,b=registers[left],registers[right]
        if op==0: result=(a+b)/2
        elif op==1: result=a*b
        elif op==2: result=np.sin(np.pi*a)
        else: result=np.exp(-3*(a+1))
        registers.append(result)
    return registers[(len(registers)-1 if nodes else 0) if output is None else output]

actors=[]
for actor in plan['actors']:
    directory=root/actor['id']
    by_case={}
    trace_count=0
    trace_path=directory/'candidates.jsonl'
    for line in trace_path.open():
        row=json.loads(line)
        by_case.setdefault((row['family'],row['task_index']),[]).append(row)
        trace_count+=1
    selected=0
    for family_index,(family,size) in enumerate(plan['families'].items()):
        for index in range(size):
            case=read(directory/f'{family}-{index}.json')
            support,query=coordinates(actor['seed'],family_index,index)
            target=replay(case['target_nodes'],support)
            order=np.random.default_rng(np.random.SeedSequence([59001,actor['seed'],family_index,index])).permutation(16)
            perm=np.empty(16,dtype=int);perm[order]=np.roll(order,-1)
            assert case['prior_goal_permutation']==perm.tolist()
            assert case['permuted_goal_max_difference']==float(np.max(np.abs(target-target[perm])))
            history=by_case.pop((family,index),[])
            seen=set()
            first_match=None
            best=min(float(np.max(np.abs(support[:,i]-target))) for i in [0,1])
            input_match=best<=plan['support_max_tolerance']
            best_at={}
            for call,row in enumerate(history,1):
                assert row['native_call']==call
                nodes=row['nodes'];identity=tuple(map(tuple,nodes))
                assert identity not in seen
                seen.add(identity)
                assert nodes==row['parent_nodes']+[row['action']] and 1<=len(nodes)<=3
                error=float(np.max(np.abs(replay(nodes,support)-target)))
                assert error==row['support_max_error']
                best=min(best,error)
                best_at[call]=best
                if error<=plan['support_max_tolerance']:
                    assert first_match is None and call==len(history)
                    first_match=row
            assert len(history)<=max(plan['budgets'])
            program_ids=set()
            for budget in plan['budgets']:
                snapshot=case['budgets'][str(budget)]
                cost=min(budget,len(history))
                assert snapshot['native_primitive_calls']==cost
                assert 0<=snapshot['neural_state_encodes']<=cost+1
                if actor['method']!='neural':assert snapshot['neural_state_encodes']==0
                assert snapshot['best_support_max_absolute_error']==best_at.get(cost,best)
                should_match=input_match or first_match is not None and len(history)<=budget
                assert snapshot['support_match']==should_match
                if should_match:
                    nodes=snapshot['nodes'];output=snapshot['output_register']
                    assert float(np.max(np.abs(replay(nodes,support,output)-target)))<=plan['support_max_tolerance']
                    if first_match is not None:assert nodes==first_match['nodes']
                    error=replay(case['target_nodes'],query)-replay(nodes,query,output)
                    maxerr=float(np.max(np.abs(error)));rmse=float(np.sqrt(np.mean(error**2)))
                    assert snapshot['query']=={'max_absolute_error':maxerr,'rmse':rmse}
                    assert snapshot['query_success']==(maxerr<=plan['query_max_tolerance'])
                    program_ids.add((tuple(map(tuple,nodes)),output))
                else:
                    assert snapshot['nodes'] is None and snapshot['query'] is None
                    assert not snapshot['query_success']
            assert len(program_ids)==case['independent_query_programs']<=1
            selected+=len(program_ids)
    assert not by_case
    actors.append({'actor':actor['id'],'cases':sum(plan['families'].values()),
                   'replayed_candidates':trace_count,'independent_query_programs':selected,
                   'trace_sha256':hashlib.sha256(trace_path.read_bytes()).hexdigest()})
receipt={'passed':True,'actors':actors,'scope':'Independent NumPy arithmetic replay of every candidate from all twelve actors, strict budget snapshots, first support match and selected independent query metrics. No new sampling or model load.'}
(root/'full-replay-audit.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt),flush=True)
