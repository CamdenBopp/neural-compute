"""Describe emitted bit strings and test whether they compose across input boundaries."""
import itertools
import json
from pathlib import Path
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_verifier import verify
from executable.verifiers import visual_segments

out=Path(__file__).resolve().parent
parent=out.parent/'two-stage-1'
def read(p):return json.loads(p.read_text())
def inspect_trace(directory,spec):
    segments=visual_segments(directory,spec)
    cursor=0
    encoded=[]
    words=[]
    word=''
    previous=0
    for (label,start,end),(gap,gstart,gend) in zip(segments[::2],segments[1::2],strict=True):
        assert abs(start-cursor)<.01 and abs(gstart-end)<.01 and gap==2 and label in (0,1)
        assert abs(end-start-spec['bit_ms'])<=2.1
        boundary=abs(gend-gstart-spec['symbol_gap_ms'])<=2.1
        assert boundary or abs(gend-gstart-spec['bit_gap_ms'])<=2.1
        encoded.append(label)
        word+=str(previous^label)
        previous=label
        if boundary:
            words.append(word)
            word=''
        cursor=gend
    assert word==''
    return words,encoded
rows=[]
for r in read(parent/'audit.json')['rows']:
    trial=parent/r['arm']/str(r['seed'])
    s=read(trial/'spec.json')
    module=trial/'attempt-0/program.wasm'
    single={}; results=[]
    for width in (1,2):
        for chars in itertools.product('ABCD',repeat=width):
            message=''.join(chars)
            d=out/r['arm']/str(r['seed'])/message
            execution=execute(module,message,d,seed=r['seed'])
            verdict=verify(d,s,message,execution)
            (d/'verification.json').write_text(json.dumps(verdict)+'\n')
            row=dict(message=message,passed=verdict['passed'])
            try:words,encoded=inspect_trace(d,s)
            except (AssertionError,ValueError) as exc:row['trace_error']=repr(exc)
            else:
                row.update(words=words,encoded=encoded)
                assert row['passed']==(words==[s['codebook'][c] for c in chars] and (d/'text.txt').read_text()=='DONE')
                if width==1:single[message]=words
                else:row['matches_singletons']=words==single.get(chars[0],[])+single.get(chars[1],[])
            results.append(row)
    rows.append(dict(arm=r['arm'],seed=r['seed'],accepted=r['passed'],wasm=sha(module),
                     expected=s['codebook'],single=single,results=results))
(out/'audit.json').write_text(json.dumps(rows,indent=2)+'\n')
for r in rows:
    print(r['arm'],r['seed'],r['accepted'],sum(x['passed'] for x in r['results']),sum(x.get('matches_singletons',False) for x in r['results']),r['single'])
