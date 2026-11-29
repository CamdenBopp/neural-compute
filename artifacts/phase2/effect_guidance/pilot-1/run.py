from collections import Counter
import json
from pathlib import Path

import numpy as np

from phase2.control_tasks import apply_native, execute, task_splits
from phase2.guided_search import actions, search
from phase2.search_experiment import coordinates

OUT = Path(__file__).resolve().parent
SPLITS = task_splits('free')
assert len(SPLITS['training']) == 110 and len(SPLITS['combinations']) == 58

class Scorer:
    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        self.w = rng.normal(size=(7,48))
        self.bias = rng.normal(size=48)
        self.encodes = self.candidates = 0

    def features(self, regs, candidates, desired):
        op, left, right = np.asarray(candidates).T
        values = np.asarray(regs)
        first = values[left]
        second = values[right] * (op < 2)[:,None]
        base = (self.w[op] + self.bias)[:,None,:] + first[:,:,None]*self.w[4] + second[:,:,None]*self.w[5]
        def transform(x):
            hidden = np.tanh(x)
            return np.concatenate([hidden, np.ones((*hidden.shape[:-1],1))],axis=-1)
        return transform(base), transform(base+desired[None,:,None]*self.w[6]).mean(axis=1)

    def fit(self, seed):
        rng = np.random.default_rng([56149,seed])
        matrices = [np.eye(49)*.01 for _ in range(2)]
        vectors = [np.zeros(49) for _ in range(2)]
        for _ in range(16):
            for nodes in SPLITS['training']:
                points = rng.uniform(-.75,.75,(16,2))
                desired = execute(nodes,points)
                regs = list(points.T)
                for ref in nodes:
                    candidates = actions(len(regs))
                    idx = candidates.index(ref)
                    features, classifier = self.features(regs,candidates,desired)
                    result = apply_native(ref[0],regs[ref[1]],regs[ref[2]])
                    matrices[0] += features[idx].T @ features[idx]
                    vectors[0] += features[idx].T @ result
                    matrices[1] += classifier.T @ classifier
                    vectors[1] += classifier[idx]
                    regs.append(result)
        self.effect, self.imitation = [np.linalg.solve(a,b) for a,b in zip(matrices,vectors)]

    def score(self,state,hidden):
        candidates = actions(len(state.registers))
        features, classifier = self.features(state.registers,candidates,state.desired)
        def probabilities(score):
            p = np.exp((score-score.max())/.1)
            return p/p.sum()
        p = probabilities(classifier @ self.imitation)
        if self.mode == 'mixed':
            predicted = features @ self.effect
            p = .5*p + .5*probabilities(-np.mean((predicted-state.desired)**2,axis=1))
            self.candidates += len(p)
        self.encodes += 1
        return dict(zip(candidates,p)),None

for seed in (101,202,303):
    model = Scorer(seed)
    model.fit(seed)
    np.savez(OUT/f'weights-{seed}.npz',w=model.w,bias=model.bias,effect=model.effect,imitation=model.imitation)
    for mode in ('imitation','mixed','residual'):
        model.mode=mode
        records=[]
        for i,nodes in enumerate(SPLITS['combinations']):
            x,q=coordinates(seed,1,i)
            start=model.candidates
            result=search(x,execute(nodes,x),'residual' if mode=='residual' else 'neural',
                          prior=None if mode=='residual' else model)
            budgets=result['budgets']
            for row in budgets.values():
                row['query_error']=float(np.max(np.abs(execute(row['nodes'],q,row['output_register'])-execute(nodes,q)))) if row['support_match'] else None
            records.append(dict(task=i,target=nodes,budgets=budgets,predicted_candidate_effects=model.candidates-start))
        with (OUT/f'{mode}-{seed}.json').open('x') as stream:
            json.dump(records,stream)
