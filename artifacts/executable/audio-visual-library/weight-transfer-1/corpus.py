"""Build a study-local direct-target SFT corpus after independent media checks."""
from pathlib import Path
import json
from executable.controller_transfer import sha
from executable.prompts import extract_final
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
lab=out.parent
original=lab/'base-audio-acquisition-1'
repair=lab/'base-audio-repair-1'
def read(p):return json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def lines(p,rows):p.write_text(''.join(json.dumps(r)+'\n' for r in rows))
jobs={j['spec']['seed']:j for j in read(original/'plan.json')['jobs']}
manifest=read(out/'plan.json')
visual={tuple(j['spec']['codebook'][x] for x in 'ABCD') for j in manifest['jobs']}
inventory=[];data={'train':[],'valid':[]}; trajectories=[];used=set()
for dataset in (original,repair):
    for r in read(dataset/'results.json'):
        if not (r['passed'] and len(r['extra'])==5 and all(r['extra'])):continue
        j=jobs[r['seed']];s=j['spec'];part=j['split']; seed=s['seed']
        assert part==r['split'] and s['modality']=='audio' and tuple(s['codebook'][x] for x in 'ABCD') not in visual
        d=dataset/part/str(seed); a=d/'attempt-0'
        g=read(a/'generation.json')
        assert g['adapter'] is None and g['temperature']==0 and g['seed']==98001
        assert read(d/'spec.json')==s and extract_final(g['text'])[1]==(a/'candidate.c').read_text()
        origin=original/part/str(seed)/'attempt-0'
        chat=read(origin/'messages.json')
        assert chat==j['chat'] and len(chat)==2
        for phase,key in [('development','dev'),('sealed','sealed')]:
            for i,msg in enumerate(j[key]):
                p=a/f'{phase}-{i}'
                assert verify(p,s,msg,read(p/'result.json'))['passed']
        for i in range(5):
            p=d/'stress'/str(i)
            v=read(p/'verification.json')
            assert verify(p,s,v['expected'],read(p/'result.json'))['passed'] and v['expected'] not in j['dev']+j['sealed']
        source_id=sha(a/'candidate.c')
        if source_id in used:continue
        used.add(source_id)
        labels=chat+[dict(role='assistant',content='```c\n'+(a/'candidate.c').read_text().rstrip()+'\n```')]
        data[part].append(dict(messages=labels))
        inventory.append(dict(split=part,kind='invented',modality='audio',task_seed=seed,source=str(a),source_sha256=source_id,
                              source_origin='verified-first-proposal' if dataset==original else 'verified-feedback-repair-distillation',
                              target_type='controller',on_policy_rl_eligible=False,components=read(d/'metrics.json')['components']))
        trajectories.append(dict(seed=seed,split=part,first_attempt=str(origin),accepted_attempt=str(a),generation_sha256=sha(a/'generation.json')))
counts={k:len(v) for k,v in data.items()}
dump(out/'eligibility.json',dict(**counts,eligible=counts['train']>=2 and counts['valid']>=1,inventory=inventory))
if counts['train']>=2 and counts['valid']>=1:
    d=out/'corpus';d.mkdir()
    for part,rows in data.items():lines(d/f'{part}.jsonl',rows)
    lines(d/'trajectories.jsonl',trajectories)
    dump(d/'manifest.json',dict(**counts,trajectories=len(trajectories),inventory=inventory,validation_seeds=[i['task_seed'] for i in inventory if i['split']=='valid'],
         file_sha256={p.name:sha(p) for p in d.iterdir()},policy='Study-local audio-controller distillation. Train only assistant controller C. All accepted outputs passed six acceptance and five stress messages. Original base request used for feedback-derived targets. No media backends, visual targets, adapter-generated sources, library publication or RL credit.'))
print(counts)
