import itertools
import json
from pathlib import Path
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.topology_transfer import messages

out=Path(__file__).resolve().parent
pilot=out.parent/'pilot-1'
def read(p):return json.loads(p.read_text())
plan=read(pilot/'plan.json')
assert read(pilot/'status.json')['state']=='complete' and sha(MODEL)==plan['model_sha256']
catalog={
    'related': ('Previously used for audio. Reads characters and maps each to a sequence of binary choices. Carries the previous choice between characters and advances a cursor by the event and pause durations.', 'input_read, nc_bit_pulse, nc_finish_sequence'),
    'unrelated': ('Previously used for audio. Reads characters and maps each to a pair of frequencies from a row and column. Adds the two oscillations over a fixed interval and appends silence.', 'input_read, sin, emit_pcm')}
for name in catalog:assert sha(pilot/f'{name}.c')==plan['sources'][name]['source_sha256']
tasks=[(str(j['spec']['seed']),messages(j['spec'],'neutral-four')[1]['content'],'related') for j in plan['jobs']]
control=read(Path(plan['sources']['unrelated']['trial'])/'spec.json')
tasks.append(('dtmf',control['rule']+' Key grid: '+str(control['key_grid'])+'. Row and column frequencies: '+str(control['rows_hz'])+' and '+str(control['columns_hz'])+'.','unrelated'))
jobs=[]
for condition in ('behavior','behavior-and-api'):
    for task,request,expected in tasks:
        for names in itertools.permutations(catalog):
            entries=[]
            for label,name in zip('AB',names):
                description,api=catalog[name]
                entries.append(label+'. '+description+(' Functions: '+api+'.' if condition=='behavior-and-api' else ''))
            chat=[dict(role='system',content='Select one previously verified routine whose source would help a programmer implement the requested behavior. Reply with exactly A, B, or NONE.'),
                  dict(role='user',content='Current task:\n'+request+'\n\nAvailable routines:\n'+'\n'.join(entries))]
            jobs.append(dict(condition=condition,task=task,names=names,expected=expected,chat=chat))
with (out/'plan.json').open('x') as f:json.dump(jobs,f,indent=2)
model=CodeModel(str(MODEL))
previous={(str(r['seed']),r['arm']):r['accepted'] for r in read(pilot/'audit.json')}
rows=[]
for i,j in enumerate(jobs):
    directory=out/f'choice-{i:02d}'
    directory.mkdir()
    g=model.generate(j['chat'],seed=98001,max_tokens=8,temperature=0,stream_path=directory/'response.txt')
    with (directory/'generation.json').open('x') as f:json.dump(g,f)
    answer=g['text'].strip()
    chosen=dict(zip('AB',j['names'])).get(answer,'none' if answer=='NONE' else 'invalid')
    rows.append(dict(choice=i,task=j['task'],condition=j['condition'],order=j['names'],answer=answer,chosen=chosen,
                     correct=chosen==j['expected'],previous_verified_outcome=previous.get((j['task'],chosen))))
(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
