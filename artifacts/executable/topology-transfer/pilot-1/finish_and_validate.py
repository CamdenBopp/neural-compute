"""Finalize one complete cohort, then apply the reviewed metadata-only fix."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parents[3]
STAGE=PROJECT/'artifacts/executable/metadata-semantics/staged-2'

def save(name,data):
 (ROOT/name).write_text(json.dumps(data,indent=2)+'\n')

def status(phase,**extra):save('postprocess-status.json',{'state':phase,'utc':datetime.now(timezone.utc).isoformat(),**extra})

def live_driver():
 process=json.loads((ROOT/'process.json').read_text());result=subprocess.run(['ps','-p',str(process['pid']),'-o','command='],capture_output=True,text=True)
 return result.returncode==0 and 'executable.topology_transfer run' in result.stdout

def execute(name,args):
 status(name)
 with (ROOT/(name+'.log')).open('xb') as log:subprocess.run([sys.executable,'-B',*args],cwd=PROJECT,stdout=log,stderr=subprocess.STDOUT,check=True)

lock=ROOT/'.postprocess-lock'
fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as stream:stream.write(str(os.getpid())+'\n')
try:
 while True:
  try:state=json.loads((ROOT/'status.json').read_text())
  except (json.JSONDecodeError,OSError):
   status('waiting_for_status_observation',scope='Transient observation failure is not a terminal study state.')
   time.sleep(5);continue
  alive=live_driver()
  if not alive:
   # The driver may complete between reading status and observing its exit.
   # Refresh evidence before declaring an interrupted study.
   try:state=json.loads((ROOT/'status.json').read_text())
   except (json.JSONDecodeError,OSError):
    time.sleep(5);continue
   if state['state']=='complete':break
   raise RuntimeError('Study driver absent without complete status; inspect without resampling')
  if state['state']=='stopped_for_inspection':
   raise RuntimeError('Study reported a terminal failure; inspect without resampling')
  status('waiting_for_registered_study',study_state=state)
  time.sleep(5)
 execute('complete-record-integrity',['-c','import runpy,sys;sys.argv=["audit_completed.py","artifacts/executable/topology-transfer/pilot-1/integrity-final.json"];runpy.run_path("artifacts/executable/topology-transfer/pilot-1/audit_completed.py",run_name="__main__")'])
 execute('complete-cohort-report',['-c','import runpy;runpy.run_path("artifacts/executable/topology-transfer/pilot-1/report_completed.py",run_name="__main__")'])
 integrity=json.loads((ROOT/'integrity-final.json').read_text());analysis=json.loads((ROOT/'descriptive-analysis.json').read_text())
 if integrity['records_checked']!=160 or not analysis['complete'] or analysis['trials']!=160:raise ValueError('Complete-cohort integrity evidence missing')
 execute('metadata-apply',[str(STAGE/'stage_and_apply.py'),'apply'])
 tests=['test_system','test_protocol','test_verifier_reference','test_feedback_control','test_storage_maintenance','test_registered_queue','test_wasm_byte_audit','test_physical_compression','test_retention_storage','test_library_atomicity','test_topology']
 execute('post-metadata-regression',['-m','unittest',*[f'executable.{name}' for name in tests]])
 execute('metadata-semantics-recheck',[str(STAGE/'test_staged.py')])
 sys.path.insert(0,str(PROJECT))
 from phase2.common import verify_baselines
 receipt={'state':'complete','cohort_trials':160,'cohort_policies':5,'baseline_integrity':verify_baselines(),'metadata_correction':str(STAGE/'applied.json'),'full_regression_log':str(ROOT/'post-metadata-regression.log'),'metadata_semantics_log':str(ROOT/'metadata-semantics-recheck.log'),'report':str(ROOT/'COMPARISON.md'),'analysis_sha256':hashlib.sha256((ROOT/'descriptive-analysis.json').read_bytes()).hexdigest(),'scope':'Registered cohort complete and integrity checked before the reviewed metadata-only source change. Regression checks run after mutation. No new neural generation, compilation counterfactuals, altered scores or historical-record rewrites in this follow-up. Broader research goal remains unfinished.'}
 save('post-study-validation.json',receipt)
 (PROJECT/'artifacts/executable/validation-latest.json').write_text(json.dumps({'validation':str(ROOT/'post-study-validation.json')},indent=2)+'\n')
 status('complete')
except Exception as error:
 status('stopped_for_inspection',error=str(error),scope='No automatic retry, resampling or undo of historical results.')
 raise
