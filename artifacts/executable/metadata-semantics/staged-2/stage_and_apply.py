"""Stage a metadata-only correction; apply only after frozen study completion."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile

ROOT=Path(__file__).resolve().parent
SOURCE=Path('executable/experiment.py')
STUDY=Path('artifacts/executable/topology-transfer/pilot-1')

def sha(data):return hashlib.sha256(data).hexdigest()

def transformed(payload):
 source=payload.decode()
 changes=[
  ("target_granularity='program'):","target_granularity='program',evaluation_policy_id=None):"),
  ("    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)\n    save(directory/'spec.json',spec)",
   "    if evaluation_policy_id is not None and (not isinstance(evaluation_policy_id,str) or not evaluation_policy_id.strip() or len(evaluation_policy_id)>128):\n        raise ValueError('Evaluation policy ID must be a nonempty string of at most128 characters')\n    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)\n    save(directory/'spec.json',spec)"),
  ("'initialization':'repair' if starting_messages is not None else 'fresh',",
   "'initialization':('repair' if parent_trial is not None or proposal_format=='edits' else 'contextual' if any(message.get('role')=='assistant' for message in initial_chat) else 'fresh'),\n            'prompt_source':'provided' if starting_messages is not None else 'constructed',\n            'evaluation_policy_id':evaluation_policy_id,")]
 for old,new in changes:
  if source.count(old)!=1:raise ValueError('Source does not match reviewed replacement boundary')
  source=source.replace(old,new,1)
 compile(source,'staged-experiment.py','exec')
 return source.encode()

def stage():
 before=SOURCE.read_bytes();after=transformed(before)
 for name,payload in [('source-before.py',before),('source-after.py',after)]:
  path=ROOT/name
  if path.exists():raise ValueError('Do not overwrite an existing stage')
  path.write_bytes(payload)
 plan={'source':str(SOURCE),'before_sha256':sha(before),'after_sha256':sha(after),
       'blocked_until_study':str(STUDY),'scope':'Metadata only: infer actual repair context independently of prompt injection and record caller-supplied evaluation policy ID. No change to generation, compilation, execution, scoring, sampler, stop rules, decoder or historical records.'}
 (ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 print(json.dumps({'staged':True,'applied':False}))

def apply():
 plan=json.loads((ROOT/'plan.json').read_text())
 state=json.loads((STUDY/'status.json').read_text())
 if state.get('state')!='complete' or not (STUDY/'comparison.json').exists():
  raise RuntimeError('Frozen study is unfinished; no source mutation permitted')
 if not json.loads((STUDY/'comparison.json').read_text()).get('complete'):
  raise RuntimeError('Complete-cohort comparison missing')
 process=json.loads((STUDY/'process.json').read_text())
 processes=subprocess.check_output(['ps','-axo','pid,command'],text=True)
 if any(' -m executable.topology_transfer ' in line for line in processes.splitlines()):
  raise RuntimeError('Frozen study process still live; wait before source mutation')
 before=SOURCE.read_bytes();after=(ROOT/'source-after.py').read_bytes()
 if sha(before)!=plan['before_sha256'] or sha(after)!=plan['after_sha256']:
  raise RuntimeError('Reviewed source hash mismatch')
 study_plan=json.loads((STUDY/'plan.json').read_text())
 if study_plan['source_sha256']['executable/experiment.py']!=sha(before):
  raise RuntimeError('Study did not use the reviewed original harness')
 with tarfile.open(STUDY/'source.tar.gz','r:gz') as archive:
  if archive.extractfile('executable/experiment.py').read()!=before:
   raise RuntimeError('Historical implementation archive differs')
 tested=json.loads((ROOT/'tests-passed.json').read_text())
 if tested['after_sha256']!=sha(after) or not tested['passed']:
  raise RuntimeError('Staged implementation has no matching test receipt')
 temporary=SOURCE.with_name('.experiment.py.metadata-staged')
 if temporary.exists():raise RuntimeError('Inspect existing temporary source')
 temporary.write_bytes(after);temporary.chmod(SOURCE.stat().st_mode & 0o777)
 os.replace(temporary,SOURCE)
 (ROOT/'applied.json').write_text(json.dumps({'before_sha256':sha(before),'after_sha256':sha(after),'study_complete':True,'scope':plan['scope']},indent=2)+'\n')
 print(json.dumps({'applied':True}))

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['stage','apply']);args=parser.parse_args()
 (stage if args.action=='stage' else apply)()
