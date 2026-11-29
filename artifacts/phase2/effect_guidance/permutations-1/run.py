import json
from pathlib import Path

import numpy as np
from phase2.control_tasks import execute,task_splits
from phase2.guided_search import actions,search
from phase2.prior_controls import FrequencyPrior
from phase2.search_experiment import coordinates

OUT=Path(__file__).resolve().parent
PILOT=OUT.parent/'pilot-1'
SPLITS=task_splits('free')

def normalize(logits):
    values=np.exp((logits-logits.max())/.1)
    return values/values.sum()

class Ranking:
    def __init__(self, weights,seed,base,key,task):
        self.weights=weights
        self.seed,self.base,self.key,self.task=seed,base,key,task
        self.frequency=FrequencyPrior(SPLITS['training'])
        self.encodes=self.candidates=0

    def score(self,state,hidden):
        candidates=actions(len(state.registers))
        op,left,right=np.asarray(candidates).T
        w,b=self.weights['w'],self.weights['bias']
        values=np.asarray(state.registers)
        lhs=values[left]
        rhs=values[right]*(op<2)[:,None]
        inputs=(w[op]+b)[:,None,:]+lhs[:,:,None]*w[4]+rhs[:,:,None]*w[5]
        def features(x):
            return np.concatenate((np.tanh(x),np.ones((*x.shape[:-1],1))),axis=-1)
        predictions=features(inputs) @ self.weights['effect']
        effect=normalize(-np.mean((predictions-state.desired)**2,axis=1))
        if self.key is not None:
            prefix=[v for node in state.nodes for v in node]
            rng=np.random.default_rng([46021,self.seed,self.task,self.key,*prefix])
            cycle=rng.permutation(len(effect))
            order=np.empty_like(cycle)
            order[cycle]=np.roll(cycle,-1)
            assert np.all(order!=np.arange(len(order)))
            effect=effect[order]
        if self.base=='imitation':
            classifier=features(inputs+state.desired[None,:,None]*w[6]).mean(axis=1)
            base=normalize(classifier @ self.weights['imitation'])
        else:
            prior,_=self.frequency.score(state,None)
            base=np.array([prior[a] for a in candidates])
        self.encodes+=1
        self.candidates+=len(effect)
        return dict(zip(candidates,.5*base+.5*effect)),None

for seed in (101,202,303):
    with np.load(PILOT/f'weights-{seed}.npz') as f:
        weights=dict(f)
    old=json.loads((PILOT/f'mixed-{seed}.json').read_text())
    for base in ('imitation','frequency'):
        for key in (None,0,1,2,3):
            rows=[]
            for i,nodes in enumerate(SPLITS['combinations']):
                support,query=coordinates(seed,1,i)
                prior=Ranking(weights,seed,base,key,i)
                result=search(support,execute(nodes,support),'neural',prior=prior)
                for budget,row in result['budgets'].items():
                    row['query_error']=float(np.max(np.abs(execute(row['nodes'],query,row['output_register'])-execute(nodes,query)))) if row['support_match'] else None
                    if base=='imitation' and key is None:
                        assert row==old[i]['budgets'][str(budget)]
                rows.append(dict(task=i,target=nodes,budgets=result['budgets'],effect_predictions=prior.candidates))
            name='aligned' if key is None else f'shuffle{key}'
            with (OUT/f'{base}-{name}-{seed}.json').open('x') as f:
                json.dump(rows,f)
