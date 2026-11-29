"""Post-hoc operand control, independent of numerical values."""
import json
from collections import Counter, defaultdict
from pathlib import Path

out = Path(__file__).resolve().parent
origin = out.parents[1] / 'exposure_training' / 'controlled-1'
plan = json.loads((origin/'plan.json').read_text())
counts = defaultdict(Counter)
for nodes in plan['training_targets']:
    for depth, (op,left,right) in enumerate(nodes):
        counts[depth,op][left,right] += 1
reference = json.loads((out/(plan['actors'][0]['id']+'.json')).read_text())
summary = defaultdict(Counter)
for row in reference['records']:
    if row['mode']!='next': continue
    depth = row['step']
    op,left,right = row['ref']
    frequencies = counts[depth,op]
    # Lexicographically first on tied counts; fall back to first legal tuple.
    pred = min(frequencies,key=lambda k:(-frequencies[k],k)) if frequencies else (0,0)
    position = 'first' if depth==0 else 'last' if depth+1==row['length'] else 'interior'
    summary[position].update(n=1,correct=int(pred==(left,right)),unseen=int(not frequencies))
(out/'operand-frequency.json').write_text(json.dumps(summary,indent=2)+'\n')
print(dict(summary))
