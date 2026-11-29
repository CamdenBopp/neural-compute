import sys
from pathlib import Path
out=Path(__file__).resolve().parent
parent=out.parent
sys.path.insert(0,str(parent))
from run import read,save,parse,bind
from executable.controller_transfer import MODEL
from executable.model import CodeModel
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
from executable.runtime import execute

plan=read(parent/'plan.json')
backend=Path(read(parent.parent/'pilot-1/plan.json')['backend']).read_text()
template=(parent.parent/'refactor-1/explicit-loop/template.c').read_text()
suffix='\n\nExtract the settings from the CURRENT task above. Replace every placeholder in this output outline. Include all four top-level keys in your single JSON response:\n{"words":{"A":"<bits>","B":"<bits>","C":"<bits>","D":"<bits>"},"signal_ms":<integer>,"bit_gap_ms":<integer>,"symbol_gap_ms":<integer>}'
save(out/'plan.json',dict(parent=str(parent/'plan.json'),suffix=suffix))
model=CodeModel(str(MODEL))
rows=[]
for arm in plan['arms']:
    for j in plan['jobs']:
        s=j['spec']; seed=s['seed']
        d=out/arm/str(seed)
        d.mkdir(parents=True)
        chat=read(parent/arm/str(seed)/'messages.json')
        chat[1]['content']+=suffix
        save(d/'messages.json',chat)
        g=model.generate(chat,seed=98001,max_tokens=256,temperature=0,stream_path=d/'response.txt')
        save(d/'generation.json',g)
        row=dict(arm=arm,seed=seed,exact=False,passed=False,checks=[])
        try:v=parse(g['text'])
        except (ValueError,TypeError) as exc:row['error']=str(exc)
        else:
            expected=dict(words=s['codebook'],signal_ms=s['bit_ms'],bit_gap_ms=s['bit_gap_ms'],symbol_gap_ms=s['symbol_gap_ms'])
            row['fields']={k:v[k]==expected[k] for k in expected}
            row['exact']=all(row['fields'].values())
            assert compile_candidate(bind(template,v),'c',d,s,backend)['ok']
            for phase,key in [('development','dev'),('sealed','sealed')]:
                if phase=='sealed' and not all(row['checks']):break
                for k,msg in enumerate(j[key]):
                    p=d/f'{phase}-{k}'
                    verdict=verify(p,s,msg,execute(d/'program.wasm',msg,p,seed=seed))
                    save(p/'verification.json',verdict)
                    row['checks'].append(verdict['passed'])
            row['passed']=len(row['checks'])==6 and all(row['checks'])
        save(d/'metrics.json',row)
        rows.append(row)
save(out/'comparison.json',rows)
