"""Reporter integration check using reused records in disposable test directories.

This is deliberately synthetic: five aliases of the completed frozen-base data.
It is not a completed experiment or evidence for any trained policy.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile

ROOT=Path(__file__).resolve().parent
plan=json.loads((ROOT/'plan.json').read_text())
base=ROOT/'base'
inputs=list(base.glob('*/metrics.json'))+list(base.glob('*/attempt-0/generation.json'))
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
spec=importlib.util.spec_from_file_location('isolated_complete_report',ROOT/'report_completed.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
with tempfile.TemporaryDirectory() as temp:
 root=Path(temp);fixture=json.loads(json.dumps(plan))
 for actor in fixture['actors']:
  actor['adapter']=None;actor['adapter_sha256']=None
  target=root/actor['id'];target.mkdir()
  for job in fixture['jobs']:(target/job['id']).symlink_to(base/job['id'],target_is_directory=True)
 (root/'plan.json').write_text(json.dumps(fixture))
 (root/'preflight.json').write_text(json.dumps({'registered_plan_sha256':hashlib.sha256((root/'plan.json').read_bytes()).hexdigest()}))
 (root/'status.json').write_text('{"state":"complete"}')
 (root/'comparison.json').write_text('{"complete":true}')
 module.ROOT=root;module.main()
 analysis=json.loads((root/'descriptive-analysis.json').read_text())
 assert analysis['trials']==160 and len(analysis['policies'])==5
 assert all(row['success']==2 and row['total']==32 for row in analysis['policies'])
 intervention=[row for row in analysis['paired_contrasts'] if row['left'].startswith('single-')]
 assert len(intervention)==16
 assert all(row['paired_tasks'].get('left_only',0)==row['paired_tasks'].get('right_only',0)==0 for row in intervention)
 width=[row for row in analysis['paired_contrasts'] if row['left']=='neutral-three' and row['right']=='neutral-four']
 assert len(width)==10 and all(row['paired_tasks'].get('right_only')==1 for row in width)
 assert len(analysis['cross_modal_source_pairs'])==80
for name,checksum in before.items():assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==checksum
receipt={'passed':True,'source_sha256':hashlib.sha256((ROOT/'report_completed.py').read_bytes()).hexdigest(),'input_records_used':32,'synthetic_aliases':5,'scope':'Disposable reporter fixture only. Actual frozen-base records were read through symlinks and unchanged. No real trained-policy conclusion, new model sample, guest execution or persistent synthetic trial data.'}
(ROOT/'reporter-fixture-test.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({'reporter_fixture_passed':True,'real_trial_records_mutated':0}))
