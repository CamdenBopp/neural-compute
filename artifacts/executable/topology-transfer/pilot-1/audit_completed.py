"""Read-only checks of complete records; do not inspect or resample partial actions."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,sys
root=Path(__file__).resolve().parent
plan=json.loads((root/'plan.json').read_text())
manifest=json.loads(Path(plan['model_manifest']).read_text())
checks=[]

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

for actor in plan['actors']:
 completed=[]
 for job in plan['jobs']:
  target=root/actor['id']/job['id'];file=target/'metrics.json'
  if not file.exists():continue
  value=json.loads(file.read_text());attempt=target/'attempt-0';g=json.loads((attempt/'generation.json').read_text())
  assert len(value['attempts'])==1 and value['generation_seed']==plan['generation_seed']
  assert g['generated_token_ids']==[int(x) for x in (attempt/'response.partial.txt.token_ids.jsonl').read_text().splitlines()]
  assert len(g['generated_token_ids'])==g['generated_tokens']
  assert g['text']==(attempt/'response.partial.txt').read_text()
  assert json.loads((attempt/'messages.json').read_text())==job['messages']
  assert json.loads((target/'spec.json').read_text())==job['spec']
  assert g['seed']==plan['generation_seed'] and g['temperature']==0 and g['max_tokens']==3600
  assert g['model_revision']==manifest['revision']
  assert g['chat_template_sha256']==manifest['tokenizer_override']['template_sha256']
  assert g['adapter_weights_sha256']==actor['adapter_sha256']
  evaluation=json.loads((target/'evaluation_manifest.json').read_text())
  assert evaluation['development']==job['development'] and evaluation['sealed']==job['sealed']
  assert max(map(len,job['development']+job['sealed']))<=job['common_max_labels']
  for stream in attempt.glob('compile*.stderr'):
   assert not any(s in stream.read_text().lower() for s in ['no space left on device','errno 28','input/output error'])
  backend=attempt/'linked-function.c'
  if backend.exists():assert sha(backend)==plan['backends'][job['spec']['modality']]['sha256']
  module=attempt/'program.wasm';executions=0
  if module.exists():
   for request in sorted(attempt.glob('*/request.json')):
    data=json.loads(request.read_text());assert data['module_sha256']==sha(module);executions+=1
  assert bool(value['attempts'][0]['development_passed'])==bool(value['attempts'][0].get('sealed'))
  completed.append(job['id'])
  checks.append({'actor':actor['id'],'job':job['id'],'metrics_sha256':sha(file),'source_and_tokens_match':True,'registered_inputs_and_actor_match':True,'execution_module_hashes_checked':executions})
 assert completed==[j['id'] for j in plan['jobs'][:len(completed)]]
report={'utc':datetime.now(timezone.utc).isoformat(),'records_checked':len(checks),'plan_sha256':sha(root/'plan.json'),'checks':checks,'scope':'Read-only snapshot of completed records only. No new inference, execution, scoring, selection, training or publication. Baseline/adapted completion may change after the snapshot. This audits recorded hashes, not historical subprocess correctness or arbitrary C behavior.'}
out=Path(sys.argv[1]);out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'records_checked':len(checks),'output':str(out)}))
