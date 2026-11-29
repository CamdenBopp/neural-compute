from collections import Counter
from pathlib import Path
import json
from PIL import Image
from executable.topology_verifier import verify
from executable.controller_transfer import MODEL,sha

out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
plan=read(out/'plan.json')
rows=read(out/'results.json')
assert len(rows)==len({(r['width'],r['seed']) for r in rows})==12
parent=out.parent/'two-stage-1'
base=(out/'audio-4/candidate.c').read_text()
for width in plan['widths']:
    d=out/f'audio-{width}'
    spec=read(d/'spec.json')
    assert sha(d/'candidate.c')==plan['source_sha'][str(width)]
    for msg in ('A','B','C','D','ABCD','DCBAAB'):
        p=d/msg
        assert verify(p,spec,msg,read(p/'result.json'))['passed']
totals=Counter()
for row in rows:
    seed,width=row['seed'],row['width']
    job=next(j for j in plan['jobs'] if j['spec']['seed']==seed)
    s=job['spec']; d=Path(row['trial']);attempt=d/'attempt-0'
    chat=read(parent/'direct'/str(seed)/'attempt-0/messages.json')
    chat[1]['content']=chat[1]['content'].replace(base,(out/f'audio-{width}/candidate.c').read_text())
    assert read(attempt/'messages.json')==chat
    generation=read(attempt/'generation.json')
    assert (generation['temperature'],generation['seed'],generation['max_tokens'],generation['adapter'])==(0,98001,3600,None)
    assert generation['model_revision']==read(MODEL)['revision']
    assert generation['generated_token_ids']==list(map(int,(attempt/'response.partial.txt.token_ids.jsonl').read_text().splitlines()))
    assert read(d/'spec.json')==s
    manifest=read(d/'evaluation_manifest.json')
    assert manifest['development']==job['dev'] and manifest['sealed']==job['sealed']
    checks=[]
    for phase,key in [('development','dev'),('sealed','sealed')]:
        for i,msg in enumerate(job[key]):
            p=attempt/f'{phase}-{i}'
            if p.exists():
                v=verify(p,s,msg,read(p/'result.json'))
                assert v['passed']==read(p/'verification.json')['passed']
                checks.append(v['passed'])
    assert row['passed']==(len(checks)==6 and all(checks))
    totals[width]+=row['passed']
    for c,count in row['counts'].items():
        p=out/'probes'/str(width)/str(seed)/c
        frames=read(p/'frames.json')
        colors=[tuple(color) for color in s['colors_rgba']]
        last=None; measured=0
        for f in frames:
            with Image.open(p/f['file']) as image:
                color=image.convert('RGBA').getpixel((0,0))
            if color in colors and color!=last:measured+=1
            last=color
        assert measured==count
contrasts={}
for j in plan['jobs']:
    seed=j['spec']['seed']
    small,large=[next(r for r in rows if r['width']==w and r['seed']==seed) for w in (3,5)]
    contrasts[seed]={c:large['counts'][c]-small['counts'][c] if c in large['counts'] and c in small['counts'] else None for c in 'ABCD'}
values=[v for group in contrasts.values() for v in group.values()]
result=dict(passed=totals,source5_minus_source3=contrasts,rises=sum(v is not None and v>0 for v in values),falls=sum(v is not None and v<0 for v in values),ties=values.count(0),missing=values.count(None))
(out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
