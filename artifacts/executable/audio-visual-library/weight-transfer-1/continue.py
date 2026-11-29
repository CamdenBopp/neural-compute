"""Serial post-baseline driver; preserve stopped or ineligible conditions."""
import json
from pathlib import Path
import subprocess
import sys
out=Path(__file__).resolve().parent
repair=out.parent/'base-audio-repair-1'
project=Path.cwd()
python=str(project/'.venv-executable/bin/python')
def read(p):return json.loads(p.read_text())
def state(**v):(out/'pipeline-status.json').write_text(json.dumps(v,indent=2)+'\n')
def call(label,args):
    state(state='running',step=label)
    with (out/f'{label}.log').open('xb') as log:
        subprocess.run([python,'-B',*map(str,args)],stdout=log,stderr=subprocess.STDOUT,check=True)
try:
    assert read(out/'base-status.json')['state']=='complete' and len(read(out/'base/results.json'))==16
    call('audio-feedback-acquisition',[repair/'run.py'])
    call('qualified-corpus',[out/'corpus.py'])
    eligibility=read(out/'eligibility.json')
    if not eligibility['eligible']:
        state(state='insufficient-qualified-audio',train=eligibility['train'],valid=eligibility['valid'])
    else:
        for seed in (7101,7102):
            actor=f'audio-{seed}'
            call(f'train-{seed}',['-m','executable.train','--data',out/'corpus','--model-manifest','artifacts/executable/model-qwen3-4b-upstream-template.json','--output',out/'adapters'/actor,'--iters','40','--seed',str(seed),'--loss-policy','assistant'])
            call(f'eval-{seed}',[out/'experiment.py',actor])
        state(state='evaluation-complete',scope='Independent audit and interpretation pending')
except Exception as exc:
    state(state='stopped-for-inspection',reason=repr(exc))
    raise
