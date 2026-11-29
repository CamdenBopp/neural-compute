import json
import re
from pathlib import Path

from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.runtime import execute
from executable.tasks import task
from executable.topology_transfer import acceptance,compile_candidate,messages,variants
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
past=out.parent/'refactor-1'
def read(path):return json.loads(path.read_text())
def save(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2)
def unique(pairs):
    result=dict(pairs)
    if len(result)!=len(pairs):raise ValueError('Duplicate key')
    return result
def parse(raw):
    text=raw.strip()
    fence=re.fullmatch(r'```(?:json)?\s*\n(.*?)\n```',text,re.S)
    value=json.loads(fence[1] if fence else text,object_pairs_hook=unique)
    if not isinstance(value,dict) or set(value)!={'words','signal_ms','bit_gap_ms','symbol_gap_ms'}:raise ValueError('Bad settings fields')
    words=value['words']
    if not isinstance(words,dict) or set(words)!=set('ABCD') or not all(isinstance(w,str) and re.fullmatch('[01]{1,32}',w) for w in words.values()):raise ValueError('Bad codebook')
    if any(type(value[k])!=int or not 1<=value[k]<=15000 for k in value if k!='words'):raise ValueError('Bad duration')
    return value

def bind(template,values):
    old='"1001", "0001", "1011", "1111"'
    new=', '.join(json.dumps(values['words'][c]) for c in 'ABCD')
    before='signal_ms = 53, bit_gap_ms = 29, symbol_gap_ms = 83'
    after=', '.join(f'{k} = {values[k]}' for k in ('signal_ms','bit_gap_ms','symbol_gap_ms'))
    assert template.count(old)==template.count(before)==1
    return template.replace(old,new).replace(before,after)

def run():
    template=(past/'explicit-loop/template.c').read_text()
    original=read(out.parent/'pilot-1/plan.json')
    assert sha(MODEL)==original['model_sha256'] and sha(original['backend'])==original['backend_sha256']
    backend=Path(original['backend']).read_text()
    jobs=read(past/'plan.json')['jobs']
    used=set()
    for p in Path('artifacts/executable').rglob('spec.json'):
        s=read(p)
        if s.get('kind')=='invented':used.add(tuple(s['codebook'][c] for c in 'ABCD'))
    for seed in range(82000,83000):
        base=task('invented',seed,'visual')
        s=variants(base)['neutral-variable']
        key=tuple(s['codebook'][c] for c in 'ABCD')
        if key in used or len({v.count('1')%2 for v in key})<2:continue
        dev,sealed,bound=acceptance(base,{'variable':s})
        jobs.append(dict(spec=s,dev=dev,sealed=sealed,bound=bound))
        used.add(key)
        if len(jobs)==8:break
    assert len(jobs)==8
    save(out/'plan.json',dict(jobs=jobs,arms=['request','reference'],model_sha256=sha(MODEL),template_sha256=sha(past/'explicit-loop/template.c')))
    model=CodeModel(str(MODEL))
    rows=[]
    for arm in ('request','reference'):
        for i,job in enumerate(jobs):
            s=job['spec']; seed=s['seed']
            target=out/arm/str(seed)
            target.mkdir(parents=True)
            chat=messages(s,'neutral-variable')
            chat[0]['content']='Extract the current task settings for an existing controller. Return only one JSON object. Use the key words for an object mapping A, B, C, D to binary strings, preserving leading zeros. Use three integer fields named signal_ms, bit_gap_ms, and symbol_gap_ms. Return no C code.'
            if arm=='reference':
                old=read(past/'explicit-loop'/str(jobs[0]['spec']['seed'])/'attempt-0/messages.json')[1]['content']
                suffix=old[old.index('\nPrevious verified audio program'):]
                assert template in suffix
                chat[1]['content']+=suffix
            save(target/'messages.json',chat)
            g=model.generate(chat,seed=98001,max_tokens=256,temperature=0,stream_path=target/'response.txt')
            save(target/'generation.json',g)
            row=dict(arm=arm,seed=seed,new=i>=4,exact=False,passed=False,checks=[])
            try:v=parse(g['text'])
            except (ValueError,TypeError) as exc:row['parse_error']=str(exc)
            else:
                expected=dict(words=s['codebook'],signal_ms=s['bit_ms'],bit_gap_ms=s['bit_gap_ms'],symbol_gap_ms=s['symbol_gap_ms'])
                row['exact']=v==expected
                row['fields']={k:v[k]==expected[k] for k in expected}
                compilation=compile_candidate(bind(template,v),'c',target,s,backend)
                assert compilation['ok']
                for phase,key in [('development','dev'),('sealed','sealed')]:
                    if phase=='sealed' and not all(row['checks']):break
                    for k,msg in enumerate(job[key]):
                        p=target/f'{phase}-{k}'
                        verdict=verify(p,s,msg,execute(target/'program.wasm',msg,p,seed=seed))
                        save(p/'verification.json',verdict)
                        row['checks'].append(verdict['passed'])
                row['passed']=len(row['checks'])==6 and all(row['checks'])
            save(target/'result.json',row)
            rows.append(row)
    save(out/'comparison.json',rows)
if __name__=='__main__':run()
