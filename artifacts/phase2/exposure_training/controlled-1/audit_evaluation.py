"""Replay saved evaluation actions and queries without running a neural model."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np
from phase2 import search_experiment as base
from phase2.exposure_training import checked

ROOT=Path('artifacts/phase2/exposure_training/controlled-1')
spec=importlib.util.spec_from_file_location('training_replay',ROOT/'audit_training.py')
native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)

def audit(actor_id):
    plan=checked(ROOT);actor=next(a for a in plan['actors'] if a['id']==actor_id)
    path=ROOT/actor_id/'complete.json';complete=json.loads(path.read_text())
    cases=complete['evaluation']['cases'];index=0;summary={}
    for family_index,(family,tasks) in enumerate(base.groups().items()):
        summary[family]={}
        for task_index,target in enumerate(tasks):
            support,query=base.coordinates(actor['seed'],family_index,task_index)
            desired=native.values(target,support)[-1]
            expected=native.values(target,query)[-1]
            for mode in plan['evaluation_modes']:
                row=cases[index];index+=1
                assert row['family']==family and row['mode']==mode
                assert row['target_nodes']==[list(n) for n in target]
                registers=[support[:,0],support[:,1]];nodes=[];stopped=False;output=None
                operations=0;undos=0;first=None
                for step,action in enumerate(row['actions']):
                    assert not stopped and step<24
                    errors=[float(np.mean((v-desired)**2)) for v in registers]
                    if min(errors)<1e-12 and first is None:first=step
                    op,left,right=action
                    if op<4:
                        assert len(nodes)<8
                        native.append(registers,action);nodes.append(native.canonical(action));operations+=1
                    elif op==4:
                        assert nodes and mode not in ['no_revision','supplied_length']
                        registers.pop();nodes.pop();undos+=1
                    else:
                        assert op==5 and mode not in ['oracle_stop','supplied_length']
                        assert 0<=left<len(registers);stopped=True;output=left
                errors=[float(np.mean((v-desired)**2)) for v in registers]
                if not stopped and len(row['actions'])<24 and min(errors)<1e-12 and first is None:
                    first=len(row['actions'])
                assert row['learned_stop']==stopped
                if row['external_stop']:
                    assert not stopped
                    if mode=='oracle_stop':
                        output=int(np.argmin(errors));assert errors[output]<1e-12
                    else:
                        assert mode=='supplied_length' and operations>=len(target)
                        output=len(registers)-1 if nodes else 0
                assert row['output_register']==output and row['nodes']==nodes
                assert row['steps']==len(row['actions']) and row['native_operations']==operations and row['undos']==undos
                assert row['first_support_success_step']==first
                assert row['budget_exhausted']==(len(row['actions'])>=24 and not stopped and not row['external_stop'])
                assert row['support_error_at_stop']==(errors[output] if output is not None else None)
                if output is None:
                    assert row['query'] is None;success=False
                else:
                    actual=native.values(nodes,query)[output];error=actual-expected
                    metrics={'rmse':float(np.sqrt(np.mean(error**2))),
                             'max_absolute_error':float(np.max(np.abs(error))),'finite_fraction':1.}
                    assert row['query']==metrics
                    success=metrics['max_absolute_error']<=1e-5
                assert row['query_success']==success and row['false_stop']==(stopped and not success)
                group=summary[family].setdefault(mode,{'tasks':0,'query_successes':0,'false_stops':0,'budget_exhaustions':0})
                group['tasks']+=1;group['query_successes']+=int(success)
                group['false_stops']+=int(row['false_stop']);group['budget_exhaustions']+=int(row['budget_exhausted'])
        for mode,group in summary[family].items():
            for key,value in group.items():assert complete['evaluation']['summary'][family][mode][key]==value
    assert index==len(cases)==1070
    result={'passed':True,'actor':actor,'replayed_evaluation_rollouts':index,
            'replayed_actions':sum(len(r['actions']) for r in cases),
            'complete_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'scope':'Independent arithmetic/action replay, correct-goal support diagnostics, query metrics, primary/ablation stopping and outcome summary. No neural generation or checkpoint selection.'}
    output=ROOT/'evaluation-audits';output.mkdir(exist_ok=True)
    (output/(actor_id+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('actors',nargs='+');args=parser.parse_args()
    for name in args.actors:audit(name)
