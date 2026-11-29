from pathlib import Path
import json
from collections import Counter
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
audit=read(out/'audit.json')
jobs=read(out/'plan.json')['jobs']
summary=Counter()
for j,r in zip(jobs,audit['details'],strict=True):
    p=out/j['split']/str(r['seed'])
    outcome=read(p/'metrics.json')
    f=outcome['attempts'][0]['feedback']
    if r['passed']:stage='passed'
    elif f.get('error'):stage='interface'
    elif f.get('compilation',{}).get('ok'):stage='development/sealed'
    else:stage='compilation'
    summary[stage]+=1
    errors={line.split('error: ',1)[1] for path in (p/'attempt-0').glob('compile-*.stderr') for line in path.read_text().splitlines() if 'error: ' in line}
    if any('signal_ms > 0 and gap_ms > 0' in e for e in errors):summary['nonpositive_duration_diagnostic']+=1
result={'stages':summary,'qualified':audit['qualified']}
(out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
