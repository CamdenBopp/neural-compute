"""Sequential local continuation; never overlap the registered MLX evaluator."""
import json,subprocess,sys,time,shutil
from pathlib import Path
from datetime import datetime,timezone
root=Path(__file__).resolve().parent
project=Path.cwd()
python=project/'.venv-executable/bin/python'
def save(**state):
 state['utc']=datetime.now(timezone.utc).isoformat()
 (root/'status.json').write_text(json.dumps(state,indent=2)+'\n')
def fail(reason):
 save(state='stopped',reason=reason)
 raise RuntimeError(reason)
while True:
 processes=subprocess.check_output(['ps','-axo','pid,command'],text=True)
 active=[line for line in processes.splitlines() if ' -m executable.request_diversity evaluate-all ' in line and 'ps -axo' not in line]
 if not active:break
 save(state='waiting_for_diagnostic',processes=active)
 time.sleep(5)
for study in ['pilot-1','order-control-1']:
 state=json.loads((project/'artifacts/executable/request-diversity'/study/'diagnostic/status.json').read_text())
 if state['state']!='complete':fail('Diagnostic did not complete: '+study)
commands=[
 ('strict-loss-smoke',['executable.train','--data','artifacts/executable/request-diversity/pilot-1/corpora/single','--model-manifest','artifacts/executable/model-qwen3-4b-upstream-template.json','--output','artifacts/executable/request-diversity/strict-loss-smoke-1','--iters','1','--seed','7201','--loss-policy','assistant']),
 ('morse',['executable.morse_transfer','run','--root','artifacts/executable/request-diversity/morse-transfer-1']),
 ('prospective',['executable.request_prospective','run','--root','artifacts/executable/request-diversity/prospective-1']),
 ('retention',['executable.request_retention','run','--root','artifacts/executable/request-diversity/retention-1'])]
completed=[]
for name,command in commands:
 if shutil.disk_usage(project).free<192*1024**2:fail('Storage guard before '+name)
 save(state='running',current=name,completed=completed,command=command)
 with (root/(name+'.log')).open('xb') as log:
  result=subprocess.run([str(python),'-B','-m',*command],cwd=project,stdout=log,stderr=subprocess.STDOUT)
 if result.returncode:fail(name+' infrastructure returned '+str(result.returncode))
 completed.append(name)
save(state='complete',completed=completed)
