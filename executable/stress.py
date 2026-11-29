"""Finite fresh-message stress probes for a retained invented-protocol program."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

import numpy as np
from executable.runtime import execute,Limits
from executable.verifiers import verify
from executable.audit_index import execution_sha256


def capacity(spec,limits=None):
    limits=limits or Limits()
    if spec['modality']=='text':return min(4096,limits.text_bytes//3)
    duration=3*spec['bit_ms']+2*spec['bit_gap_ms']+spec['symbol_gap_ms']
    if spec['modality']=='visual':
        return min(4096,(limits.frames-1)//6,limits.simulated_ms//duration)
    return min(4096,limits.audio_samples//(duration*spec['sample_rate']//1000))


def audit(trial,output,seed=7401):
    trial=Path(trial);output=Path(output);output.mkdir(parents=True,exist_ok=False)
    metrics=json.loads((trial/'metrics.json').read_text())
    if not metrics['success']:raise ValueError('Audit requires an already verified acquisition')
    spec=json.loads((trial/'spec.json').read_text())
    if spec['kind']!='invented':raise ValueError('This audit is specific to the invented protocol')
    selected=trial/f"attempt-{metrics['attempts'][-1]['attempt']}"
    limit=capacity(spec);rng=np.random.default_rng(seed)
    messages=list('ABCD')+[a+b for a in 'ABCD' for b in 'ABCD']
    for length in sorted({7,16,32,64,128,256,512,1024,limit}):
        if 0<length<=limit:messages.append(''.join(rng.choice(list('ABCD'),length)))
    boundary=None
    if limit<4096:boundary=''.join(rng.choice(list('ABCD'),limit+1))
    tests=[]
    for index,message in enumerate(messages+([boundary] if boundary else [])):
        target=output/f'case-{index}'
        execution=execute(selected/'program.wasm',message,target,seed=seed)
        verdict=verify(target,spec,message,execution)
        (target/'verification.json').write_text(json.dumps(verdict,indent=2)+'\n')
        tests.append({'message':message,'length':len(message),'within_resource_domain':len(message)<=limit,'execution':execution,'verification':verdict})
    valid=[test for test in tests if test['within_resource_domain']]
    result={'utc':datetime.now(timezone.utc).isoformat(),'source_trial':str(trial.resolve()),
            'module_sha256':hashlib.sha256((selected/'program.wasm').read_bytes()).hexdigest(),
            'execution_sha256':execution_sha256(selected/'program.wasm'),
            'modality':spec['modality'],'task_seed':spec['seed'],'maximum_labels_from_default_output_limits':limit,
            'in_domain_passed':sum(test['verification']['passed'] for test in valid),'in_domain_total':len(valid),
            'scope':'Finite nonempty-message probes, not proof. Over-budget cases are diagnostic and excluded from in-domain accuracy. Resource success need not imply full-message correctness.',
            'tests':tests}
    (output/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    entry=Path('artifacts/executable/library')/result['module_sha256']
    if (entry/'provenance.json').exists():
        audits=entry/'stress_audits';audits.mkdir(exist_ok=True)
        key=hashlib.sha256(str(output.resolve()).encode()).hexdigest()
        note={key:result[key] for key in ['utc','module_sha256','execution_sha256','in_domain_passed','in_domain_total','scope']}
        note.update(summary=str((output/'summary.json').resolve()),
                    failed_in_domain_lengths=[test['length'] for test in valid if not test['verification']['passed']],
                    tested_in_domain_lengths=sorted({test['length'] for test in valid}))
        (audits/(key+'.json')).write_text(json.dumps(note,indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser();parser.add_argument('trial',type=Path);parser.add_argument('--output',type=Path);parser.add_argument('--seed',type=int,default=7401)
    args=parser.parse_args();output=args.output or Path('artifacts/executable/stress')/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    result=audit(args.trial,output,args.seed)
    print(json.dumps({'output':str(output),'passed':result['in_domain_passed'],'total':result['in_domain_total'],'resource_capacity_labels':result['maximum_labels_from_default_output_limits']}))


if __name__=='__main__':main()
