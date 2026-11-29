"""Trusted fixture ceiling at the shared longest-message domain, not model output."""
import json
from pathlib import Path
from executable.tasks import task
from executable.topology_transfer import variants,acceptance,compile_candidate
from executable.test_topology import fixture_source
from executable.topology_verifier import verify
from executable.runtime import execute
root=Path('artifacts/executable/topology-transfer/validation-1/native-boundaries')
root.mkdir(exist_ok=False)
base=task('invented',42001,'visual');versions=variants(base)
_,_,bound=acceptance(base,versions);message=('ABCD'*((bound+3)//4))[:bound];rows=[]
backend_root=Path('artifacts/executable/request-diversity/prospective-1/single-7101')
for condition in ['neutral-three','neutral-four','neutral-variable']:
 for modality in ['visual','audio']:
  spec=dict(versions[condition],modality=modality);target=root/(condition+'-'+modality)
  target.mkdir();(target/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
  backend=(backend_root/f'{modality}-instrumented.c').read_text()
  compilation=compile_candidate(fixture_source(spec),'c',target,spec,backend)
  if not compilation['ok']:raise RuntimeError(compilation)
  execution=execute(target/'program.wasm',message,target/'output')
  verdict=verify(target/'output',spec,message,execution)
  (target/'verification.json').write_text(json.dumps(verdict,indent=2)+'\n')
  if not verdict['passed']:raise RuntimeError(verdict)
  rows.append({'condition':condition,'modality':modality,'message_length':len(message),'passed':True})
(root/'summary.json').write_text(json.dumps({'rows':rows,'passed':len(rows),'total':6,'scope':'Exact native fixture only, no neural acquisition, no library publication or SFT target. Does not change scoring or default resource limits.'},indent=2)+'\n')
print(json.dumps({'passed':len(rows),'total':6,'common_label_bound':bound}))
