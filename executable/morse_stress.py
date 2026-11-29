"""Registered input-class audit, separate from neural acquisition feedback."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path

import numpy as np
from executable.experiment import save
from executable.tasks import MORSE
from executable.verifiers import verify


def duration_ms(message,unit=35):
    words=message.upper().split();total=0
    for wi,word in enumerate(words):
        for ci,char in enumerate(word):
            marks=MORSE[char]
            total+=sum(1 if mark=='.' else 3 for mark in marks)+len(marks)-1
            total+=7 if ci==len(word)-1 and wi<len(words)-1 else 3
    return total*unit


def prepare(root):
    root=Path(root);acquisition=json.loads((root/'plan.json').read_text())
    if (root/'summary.json').exists() or (root/'trials').exists():raise ValueError('Register stress before generation')
    if (root/'stress-plan.json').exists():raise ValueError('Stress plan already registered')
    seen={m for job in acquisition['jobs'] for split in ['development','sealed'] for m in job[split]}
    candidates=list(MORSE)+['hello world','  cq\tcq\n de   k1abc  ','0123456789','./-=?+@,','aBc xYz']
    alphabet=list(MORSE)
    candidates+=[''.join(alphabet[i:i+12]) for i in range(0,len(alphabet),12)]
    rng=np.random.default_rng(108001)
    candidates+=[''.join(rng.choice(alphabet,12)) for _ in range(8)]
    messages=[]
    for message in candidates:
        if message not in seen and message not in messages:
            if not 0<duration_ms(message)<=15000:raise ValueError('Stress case outside common duration contract')
            messages.append(message)
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'messages':messages,'expected_durations_ms':[duration_ms(m) for m in messages],
          'scope':'Finite fresh messages, including every supported single character, lowercase, punctuation, collapsed whitespace and length-12 combinations. Not all messages or a proof. No stress feedback is supplied to neural generation or repair.',
          'policy':'Audit every originally successful controller without candidate replacement. Failed stress remains a negative result; do not retry the original acquisition after inspecting stress.'}
    save(root/'stress-plan.json',plan);print(json.dumps({'messages':len(messages),'maximum_ms':max(plan['expected_durations_ms'])}))


def run(root):
    from executable.runtime import execute
    root=Path(root);plan=json.loads((root/'stress-plan.json').read_text());acquisition=json.loads((root/'plan.json').read_text())
    summary=json.loads((root/'summary.json').read_text())
    if summary['completed']!=summary['expected']:raise ValueError('Finish all registered acquisition seeds first')
    output=root/'stress';output.mkdir(exist_ok=False);rows=[]
    for job in acquisition['jobs']:
        trial=root/'trials'/job['id'];metrics=json.loads((trial/'metrics.json').read_text())
        if not metrics['success']:continue
        selected=trial/f"attempt-{metrics['attempts'][-1]['attempt']}";tests=[]
        for index,message in enumerate(plan['messages']):
            target=output/job['id']/f'case-{index}'
            execution=execute(selected/'program.wasm',message,target,seed=108001)
            verdict=verify(target,job['spec'],message,execution)
            marker=(target/'text.txt').read_text() if (target/'text.txt').exists() else None
            verdict['completion_marker_passed']=marker=='DONE'
            if marker!='DONE':verdict.update(passed=False,error='Missing or duplicate finish marker')
            save(target/'verification.json',verdict)
            tests.append({'message':message,'expected_duration_ms':duration_ms(message),'passed':verdict['passed'],'error':verdict.get('error'),'directory':str(target)})
        rows.append({'job':job['id'],'passed':sum(t['passed'] for t in tests),'total':len(tests),'tests':tests})
        save(output/'summary.json',{'controllers':rows,'scope':plan['scope']})
    result={'controllers':rows,'scope':plan['scope'],'original_successful_controllers':summary['success'],'audited':len(rows)}
    save(output/'summary.json',result);print(json.dumps(result,indent=2))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run']);parser.add_argument('--root',type=Path,required=True);args=parser.parse_args()
    prepare(args.root) if args.action=='prepare' else run(args.root)


if __name__=='__main__':main()
