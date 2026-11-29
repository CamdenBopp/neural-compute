"""Complete-cohort descriptive report; never sample or rescore a program."""
from collections import Counter,defaultdict
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[3]))

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def paired(outcomes,left,right):
 result=Counter()
 for a,b in zip(left,right):
  x,y=outcomes[a],outcomes[b]
  result['both_pass' if x and y else 'left_only' if x else 'right_only' if y else 'both_fail']+=1
 return dict(result)

def main():
 state=json.loads((ROOT/'status.json').read_text())
 if state.get('state')!='complete':raise RuntimeError('Complete registered cohort required; no report written')
 comparison=json.loads((ROOT/'comparison.json').read_text())
 if not comparison['complete']:raise RuntimeError('Registered comparison incomplete')
 plan=json.loads((ROOT/'plan.json').read_text())
 if sha(ROOT/'plan.json')!=json.loads((ROOT/'preflight.json').read_text())['registered_plan_sha256']:
  raise ValueError('Scientific registration changed')
 from executable.wasm_byte_audit import views
 records=[];generations={};outcomes={};seen=set()
 for actor in plan['actors']:
  for job in plan['jobs']:
   target=ROOT/actor['id']/job['id'];path=target/'metrics.json';m=json.loads(path.read_text());a=m['attempts'][0];directory=target/'attempt-0';g=json.loads((directory/'generation.json').read_text());f=a['feedback']
   if len(m['attempts'])!=1 or m.get('parent_trial') is not None:raise ValueError('Unexpected proposal history')
   if len(list(target.glob('attempt-*')))!=1:raise ValueError('Unexpected additional attempts')
   if json.loads((directory/'messages.json').read_text())!=job['messages']:raise ValueError('Request drift')
   if [x['role'] for x in job['messages']]!=['system','user']:raise ValueError('Non-fresh public context')
   for k,v in {'seed':99101,'temperature':0,'top_p':1.0,'top_k':0,'max_tokens':3600}.items():
    if g[k]!=v:raise ValueError('Sampler drift')
   if g['adapter_weights_sha256']!=actor['adapter_sha256']:raise ValueError('Actor mismatch')
   generations[(actor['id'],job['id'])]=g
   if actor['id']!='base' and g['prompt_token_ids']!=generations[('base',job['id'])]['prompt_token_ids']:
    raise ValueError('Paired tokenized request differs')
   ev=json.loads((target/'evaluation_manifest.json').read_text())
   if ev['development']!=job['development'] or ev['sealed']!=job['sealed']:raise ValueError('Acceptance drift')
   compiled=bool(f.get('compilation',{}).get('ok'))
   dev=f.get('development',[]);sealed=a.get('sealed',[])
   if bool(a['development_passed'])!=bool(sealed) or sealed and len(sealed)!=4:raise ValueError('Sealed boundary drift')
   stage='accepted' if m['success'] else 'sealed' if a['development_passed'] else 'parse_or_policy' if f.get('error') else 'compilation' if not compiled else 'development_execution' if any(not x['execution'].get('ok') for x in dev) else 'development_media_or_finish'
   executions=dev+sealed;fuels=[x['execution']['fuel_used'] for x in executions if 'fuel_used' in x['execution']]
   candidate=directory/'candidate.c';module=directory/'program.wasm';identity=views(module.read_bytes()) if module.exists() else None
   record={'actor':actor['id'],'job':job['id'],'condition':job['condition'],'modality':job['spec']['modality'],'task_seed':job['spec']['seed'],'success':m['success'],'compiled':compiled,'stage':stage,'hit_token_cap':g['hit_token_cap'],'prompt_tokens':g['prompt_tokens'],'generated_tokens':g['generated_tokens'],'generation_seconds':g['seconds'],'peak_mlx_bytes':g['peak_mlx_bytes'],'candidate_bytes':candidate.stat().st_size if candidate.exists() else None,'candidate_sha256':sha(candidate) if candidate.exists() else None,'raw_wasm_bytes':identity['raw_bytes'] if identity else None,'core_section_bytes':identity['core_sections_bytes'] if identity else None,'execution_cases':len(executions),'fuel_measured_cases':len(fuels),'observed_fuel_sum':sum(fuels),'metrics_sha256':sha(path)}
   records.append(record);outcomes[(actor['id'],job['id'])]=m['success'];seen.add(path.resolve())
 if seen!={p.resolve() for p in ROOT.glob('*/*/metrics.json')}:raise ValueError('Unexpected unreported trial')
 summaries=[]
 for actor in plan['actors']:
  rows=[x for x in records if x['actor']==actor['id']];conditions={}
  for condition in ['original-three','neutral-three','neutral-four','neutral-variable']:
   for modality in ['visual','audio']:
    group=[x for x in rows if x['condition']==condition and x['modality']==modality]
    if len(group)!=4:raise ValueError('Incomplete condition')
    conditions[condition+'/'+modality]={'success':sum(x['success'] for x in group),'total':4,'capped':sum(x['hit_token_cap'] for x in group),'compiled':sum(x['compiled'] for x in group),'generated_tokens':sum(x['generated_tokens'] for x in group),'failure_stages':dict(Counter(x['stage'] for x in group))}
  summaries.append({'actor':actor['id'],'conditions':conditions,'success':sum(x['success'] for x in rows),'total':len(rows),'capped':sum(x['hit_token_cap'] for x in rows),'compiled':sum(x['compiled'] for x in rows),'generated_tokens':sum(x['generated_tokens'] for x in rows),'prompt_tokens':sum(x['prompt_tokens'] for x in rows),'peak_mlx_bytes':max(x['peak_mlx_bytes'] for x in rows),'observed_execution_cases':sum(x['execution_cases'] for x in rows),'observed_fuel_sum':sum(x['observed_fuel_sum'] for x in rows)})
 contrasts=[]
 for actor in plan['actors']:
  for modality in ['visual','audio']:
   def keys(condition):return [(actor['id'],f'{condition}-{modality}-{seed}') for seed in plan['selected_seeds']]
   for left,right in [('original-three','neutral-three'),('neutral-three','neutral-four'),('neutral-three','neutral-variable')]:
    contrasts.append({'actor':actor['id'],'modality':modality,'left':left,'right':right,'paired_tasks':paired(outcomes,keys(left),keys(right))})
 for seed in [7101,7102]:
  for condition in ['original-three','neutral-three','neutral-four','neutral-variable']:
   for modality in ['visual','audio']:
    ids=[f'{condition}-{modality}-{s}' for s in plan['selected_seeds']]
    contrasts.append({'condition':condition,'modality':modality,'left':f'single-{seed}','right':f'aligned-{seed}','paired_tasks':paired(outcomes,[(f'single-{seed}',j) for j in ids],[(f'aligned-{seed}',j) for j in ids])})
 source_pairs=[];lookup={(x['actor'],x['job']):x for x in records}
 for actor in plan['actors']:
  for seed in plan['selected_seeds']:
   for condition in ['original-three','neutral-three','neutral-four','neutral-variable']:
    visual=lookup[(actor['id'],f'{condition}-visual-{seed}')];audio=lookup[(actor['id'],f'{condition}-audio-{seed}')]
    source_pairs.append({'actor':actor['id'],'condition':condition,'seed':seed,'visual_success':visual['success'],'audio_success':audio['success'],'source_byte_identical':visual['candidate_sha256']==audio['candidate_sha256'] if visual['candidate_sha256'] and audio['candidate_sha256'] else None})
 result={'complete':True,'utc':datetime.now(timezone.utc).isoformat(),'trials':len(records),'task_configurations':4,'policies':summaries,'paired_contrasts':contrasts,'cross_modal_source_pairs':source_pairs,'records':records,'plan_sha256':sha(ROOT/'plan.json'),'registered_comparison_sha256':sha(ROOT/'comparison.json'),'analysis_source_sha256':sha(__file__),'scope':'Complete registered cohort, descriptive post-hoc cost/failure/source audit. No new inference, compilation, execution, scoring, selection or publication. Four task configurations, not160 independent algorithms. Modeled intervention pairs share training data/base model. No p-values or population-rate claim.','limits':'Costs include emitted source versus provided backend separately. Raw/core module sizes are representations, not skill counts. Fuel covers actually executed cases; sealed cases exist only after development success, so totals have selection-dependent denominators. Generation timing is not matched and MLX peak memory is allocator telemetry, not total machine RAM. Identical controller source supports finite portability; different source does not prove different algorithms.'}
 (ROOT/'descriptive-analysis.json').write_text(json.dumps(result,indent=2)+'\n')
 lines=['# Complete word-length comparison','',result['scope'],'']
 for modality in ['visual','audio']:
  lines += ['## '+modality.capitalize(),'','| Policy | Explicit three | Neutral three | Neutral four | Neutral variable |','|---|---:|---:|---:|---:|']
  for summary in summaries:
   cells=[str(summary['conditions'][c+'/'+modality]['success'])+'/4' for c in ['original-three','neutral-three','neutral-four','neutral-variable']]
   lines.append('| '+summary['actor']+' | '+' | '.join(cells)+' |')
  lines += ['']
 lines += ['## Proposal and compilation costs','','| Policy | Accepted /32 | Capped /32 | Compiled /32 | Generated tokens |','|---|---:|---:|---:|---:|']
 for row in summaries:lines.append(f"| {row['actor']} | {row['success']} | {row['capped']} | {row['compiled']} | {row['generated_tokens']} |")
 lines += ['',result['limits'],'','The historical raw initialization/profile labels are interpreted using provenance-notes.json. No old metadata was rewritten. These results do not establish autonomous vocabulary acquisition, general algorithm learning, stable retention or standalone rendering.','']
 (ROOT/'COMPARISON.md').write_text('\n'.join(lines))
 print(json.dumps({'complete':True,'trials':len(records),'policies':len(summaries)}))

if __name__=='__main__':main()
