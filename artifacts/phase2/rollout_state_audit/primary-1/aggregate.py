"""Aggregate recorded held-out-combination supervisor disagreements."""
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,json
root=Path(__file__).resolve().parent
groups=defaultdict(Counter)
for line in (root/'cases.jsonl').open():
 item=json.loads(line)
 if item['family']!='combinations':continue
 topology,seed,policy=item['model'].split('/')
 counts=groups[(topology,policy)];counts['tasks']+=1;counts['query_successes']+=item['query_success']
 first=item['first_disagreement']
 if not first:continue
 counts['canonical_disagreement_tasks']+=1
 counts['first_at_step_zero']+=first['step']==0
 counts['first_proposed_primitive']+=first['action'][0]<4
 counts['first_proposed_stop']+=first['action'][0]==5
 counts['first_proposed_undo']+=first['action'][0]==4
 counts['first_operand_disagreement']+=first['disagreement']=='operation_operands'
 counts['first_outside_training_state_filters']+=bool(first['training_state_exclusions'])
report={'groups':[{'topology':key[0],'policy':key[1],**dict(value)} for key,value in groups.items()],
 'cases_sha256':hashlib.sha256((root/'cases.jsonl').read_bytes()).hexdigest(),
 'scope':'Three seeds summed descriptively within fixed topology/policy; shared tasks and teacher rule, not an independent population estimate. Counts label disagreement with the canonical supervisor, not semantic necessity of one exact program.'}
(root/'held-combination-summary.json').write_text(json.dumps(report,indent=2)+'\n')
