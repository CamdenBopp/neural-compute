"""Inventory comparable recorded audio tasks before selecting any training data."""
from collections import Counter
import hashlib
import json
from pathlib import Path

out=Path(__file__).resolve().parent
root=Path('artifacts/executable')
rows=[]
for name in ('controller-transfer/pilot-1','topology-transfer/pilot-1','request-diversity/prospective-1'):
    for path in sorted((root/name).rglob('metrics.json')):
        d=path.parent
        spec=json.loads((d/'spec.json').read_text())
        if (spec['kind'],spec['modality'])!=('invented','audio'):continue
        met=json.loads(path.read_text())
        if not met['success']:continue
        action=d/f"attempt-{met['attempts'][-1]['attempt']}"
        gen=json.loads((action/'generation.json').read_text())
        src=action/'candidate.c'
        assert src.is_file()
        assert met['attempts'][-1]['sealed'] and all(v['verification']['passed'] for v in met['attempts'][-1]['sealed'])
        rows.append(dict(trial=str(d),study=name,adapter=gen['adapter_weights_sha256'],source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                         codebook=spec['codebook'],seed=spec['seed'],linked_renderer=True))
by_group={}
for label,group in [('base',[r for r in rows if r['adapter'] is None]),('adapted',[r for r in rows if r['adapter'] is not None])]:
    by_group[label]=dict(records=len(group),distinct_C_sources=len({r['source_sha256'] for r in group}),
                         distinct_codebooks=len({tuple(r['codebook'][c] for c in 'ABCD') for r in group}))
(out/'summary.json').write_text(json.dumps(dict(groups=by_group,rows=rows,scope='Three named controlled cohorts with existing local trial records. Reused external trial pointers are outside this count. Linked controller C only; no renderer acquisition, eligibility determination, exports or new training.'),indent=2)+'\n')
print(by_group)
