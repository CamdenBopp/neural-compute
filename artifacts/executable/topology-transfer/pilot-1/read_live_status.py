"""Observe one registered study without generating, executing or mutating it."""
from pathlib import Path
import json,subprocess
from datetime import datetime,timezone
root=Path(__file__).resolve().parent
state=json.loads((root/'status.json').read_text());plan=json.loads((root/'plan.json').read_text());process=json.loads((root/'process.json').read_text());pid=process['pid']
query=subprocess.run(['ps','-p',str(pid),'-o','command='],capture_output=True,text=True)
live=query.returncode==0 and 'executable.topology_transfer run' in query.stdout
counts={a['id']:sum((root/a['id']/j['id']/'metrics.json').exists() for j in plan['jobs']) for a in plan['actors']}
report={'utc':datetime.now(timezone.utc).isoformat(),'state':state['state'],'driver_pid':pid,'driver_live':live,'completed':sum(counts.values()),'total':len(plan['actors'])*len(plan['jobs']),'policies':counts}
if state['state']=='running':
 report.update(actor=state['actor'],job=state['job'])
 stream=root/state['actor']/state['job']/'attempt-0/response.partial.txt.token_ids.jsonl'
 if stream.exists():report['current_tokens']=len(stream.read_text().splitlines())
print(json.dumps(report))
