import json
from pathlib import Path
from executable.verifiers import visual_segments
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
rows=read(out/'results.json')
checks=[]
for r in rows:
    s=read(Path(r['trial'])/'spec.json')
    for c in 'ABCD':
        p=out/'probes'/str(r['width'])/str(r['seed'])/c
        if not (p/'frames.json').exists():continue
        seg=visual_segments(p,s)
        encoded=[v for v,t,u in seg if v in (0,1)]
        word=''.join(str(a^b) for a,b in zip(encoded,[0]+encoded))
        gaps=[b-a for v,a,b in seg if v==2]
        assert len(gaps)==len(encoded)
        lengths=[b-a for v,a,b in seg if v!=2]
        timed=all(abs(t-s['bit_ms'])<=2.1 for t in lengths) and all(abs(t-s['bit_gap_ms'])<=2.1 for t in gaps[:-1]) and abs(gaps[-1]-s['symbol_gap_ms'])<=2.1
        checks.append(dict(width=r['width'],seed=r['seed'],label=c,word=word,expected=s['codebook'][c],timed=timed,actual_gaps=gaps))
(out/'bit-check.json').write_text(json.dumps(checks,indent=2)+'\n')
for width in (3,4,5):
    g=[r for r in checks if r['width']==width]
    print(width,[(r['seed'],r['label'],r['word'],r['expected'],r['timed']) for r in g if r['word']!=r['expected'] or not r['timed']])
