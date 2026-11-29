"""Post-hoc diagnostic using the privileged reference prefix, outside search."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import numpy as np
from phase2.control_tasks import apply_native,execute,task_splits
from phase2.guided_search import actions
from phase2.search_experiment import coordinates

counts=defaultdict(Counter)
for seed in (101,202,303):
    for idx,nodes in enumerate(task_splits('free')['combinations']):
        x,_=coordinates(seed,1,idx)
        regs=list(x.T)
        goal=execute(nodes,x)
        mse=lambda v: float(np.mean((v-goal)**2))
        for pos,node in enumerate(nodes):
            candidates=actions(len(regs))
            vals=[apply_native(op,regs[left],regs[right]) for op,left,right in candidates]
            value=vals[candidates.index(node)]
            bucket='last' if pos+1==len(nodes) else 'first' if pos==0 else 'interior'
            err=mse(value)
            better=sum(mse(v)<err-1e-12 for v in vals)
            counts[bucket].update(total=1,as_close_as_best=int(better==0),
                                  worse_than_best_existing=int(err>min(map(mse,regs))+1e-12),
                                  worse_than_both_inputs=int(err>max(map(mse,regs[:2]))+1e-12))
            regs.append(value)
out=Path(__file__).resolve().parent
(out/'exact-distance.json').write_text(json.dumps(counts,indent=2)+'\n')
print(counts)
