"""Run already registered studies sequentially within the local memory budget."""
from datetime import datetime,timezone
import hashlib,json,os,subprocess,time
from pathlib import Path

ROOT=Path.cwd()
OUTPUT=ROOT/'artifacts/executable/controlled-queue-20261124'
PYTHON=ROOT/'.venv-executable/bin/python'
WAIT_PID=74468
PILOT='artifacts/executable/morse-controller/pilot-1'
STYLE='artifacts/executable/controller-transfer/wording-diagnostic-1'
CONTROL='artifacts/executable/morse-controller/code-model-control-1'
JOBS=[
    ('morse-original-stress','executable.morse_stress',['run','--root',PILOT],PILOT+'/stress.log'),
    ('request-style-base','executable.controller_transfer',['evaluate','--root',STYLE,'--arm','base'],STYLE+'/base.log'),
    ('request-style-adapted','executable.controller_transfer',['evaluate','--root',STYLE,'--arm','adapted'],STYLE+'/adapted.log'),
    ('request-style-comparison','executable.controller_transfer',['summarize','--root',STYLE],STYLE+'/comparison.log'),
    ('morse-code-model','executable.morse_controller',['run','--root',CONTROL],CONTROL+'/acquisition.log'),
    ('morse-code-model-stress','executable.morse_stress',['run','--root',CONTROL],CONTROL+'/stress.log'),
]


def save(name,value):
    path=OUTPUT/name;temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(value,indent=2)+'\n');temporary.replace(path)


def alive(pid):
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False


def main():
    os.chdir(ROOT);OUTPUT.mkdir(exist_ok=False)
    plan={'utc':datetime.now(timezone.utc).isoformat(),'waiting_for_pid':WAIT_PID,'jobs':JOBS,
          'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'scope':'Scheduling only: no model/prompt/decoder/training changes. Separate processes release model memory between studies. Stop on infrastructure errors; negative experimental outcomes are retained and do not stop the queue.'}
    save('plan.json',plan);save('status.json',{'state':'waiting','pid':WAIT_PID,'completed':[]})
    while alive(WAIT_PID):time.sleep(5)
    summary=json.loads((ROOT/PILOT/'summary.json').read_text())
    if summary['completed']!=summary['expected']:raise RuntimeError('Original Morse acquisition did not complete')
    completed=[]
    for name,module,args,log_path in JOBS:
        command=[str(PYTHON),'-B','-m',module,*args]
        save('status.json',{'state':'running','current':name,'command':command,'completed':completed})
        with (ROOT/log_path).open('xb') as log:
            result=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        completed.append({'job':name,'returncode':result.returncode,'log':log_path})
        if result.returncode:
            save('status.json',{'state':'failed','current':name,'completed':completed});raise RuntimeError('Queued infrastructure failed: '+name)
    save('status.json',{'state':'complete','completed':completed})


if __name__=='__main__':main()
