"""Audit the entire fixed factorial only after its terminal completion."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from executable.morse_roles import check

root=Path('artifacts/executable/morse-controller/role-binding-1')
def read(path):return json.loads(path.read_text())
assert read(root/'status.json')['state']=='complete'
plan=check(root)
comparison=read(root/'comparison.json')
assert comparison['complete'] and len(comparison['rows'])==28
published=read(root/'library-publication.json')['entries']
assert len(published)==21
rows=[]
for entry, reported in zip(plan['entries'],comparison['rows']):
    directory=root/entry['id'];trial=directory/'trials/6201'
    metrics=read(trial/'metrics.json');generation=read(trial/'attempt-0/generation.json')
    assert len(metrics['attempts'])==1
    feedback=metrics['attempts'][0]['feedback']
    if metrics['success']:stage='accepted'
    elif 'error' in feedback:stage='parse_or_policy'
    elif not feedback.get('compilation',{}).get('ok'):stage='compilation'
    elif any(not x['execution']['ok'] for x in feedback.get('development',[])):stage='runtime'
    else:stage='media_or_finish'
    if not entry['reused']:
        assert metrics['initialization']=='fresh' and metrics['prompt_source']=='provided'
        assert metrics['evaluation_policy_id']=='morse-media-v1-exact-DONE'
        assert metrics['parent_trial'] is None
    stress=read(directory/'stress/summary.json')
    assert stress['audited']==int(metrics['success'])
    required=len(read(directory/'stress-plan.json')['messages'])
    assert required==61
    qualified=metrics['success'] and stress['audited']==1 and bool(stress['controllers']) and all(
        c['passed']==c['total']==required for c in stress['controllers'])
    if not entry['reused']:
        pub=next(p for p in published if p['condition']==entry['id'])
        assert pub['acceptance_success']==metrics['success']
        assert pub['registered_stress_qualified']==qualified
        assert bool(pub['library_entry'])==bool(qualified)
    assert reported['success']==metrics['success']
    rows.append({'actor':entry['actor'],'condition':entry['condition'],'reused':entry['reused'],
                 'stage':stage,'success':metrics['success'],'hit_token_cap':generation['hit_token_cap'],
                 'generated_tokens':generation['generated_tokens'],'stress_qualified':bool(qualified),
                 'error':feedback.get('error'),
                 'metrics_sha256':hashlib.sha256((trial/'metrics.json').read_bytes()).hexdigest()})
groups={}
for condition in ['original','carrier-name','explicit-binding','both']:
    subset=[r for r in rows if r['condition']==condition]
    assert len(subset)==7
    groups[condition]={'cases':7,'successes':sum(r['success'] for r in subset),
                       'token_caps':sum(r['hit_token_cap'] for r in subset),
                       'generated_tokens':sum(r['generated_tokens'] for r in subset),
                       'stages':dict(Counter(r['stage'] for r in subset)),
                       'stress_qualified':sum(r['stress_qualified'] for r in subset)}
result={'passed':True,'groups':groups,'rows':rows,
        'new_proposals':sum(not r['reused'] for r in rows),
        'new_generated_tokens':sum(r['generated_tokens'] for r in rows if not r['reused']),
        'scope':'Read-only complete-factorial audit. Stages identify first observed blocking layer, not a proven underlying cause. Reused original samples remain historical metadata; no resampling or candidate correction.'}
(root/'completed-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='rows'}),flush=True)
