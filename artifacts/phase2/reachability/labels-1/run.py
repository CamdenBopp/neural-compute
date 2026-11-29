import json
from pathlib import Path
import numpy as np
from phase2.control_tasks import apply_native, execute, fingerprint, legal_training_prefix, task_splits
from phase2.guided_search import actions, search
from phase2.prior_controls import FrequencyPrior
from phase2.search_experiment import coordinates

OUT=Path(__file__).resolve().parent
splits=task_splits('free')
train=splits['training']
target_ids={fingerprint(program) for program in train}
distances={}
def enumerate_paths(prefix):
    found={}
    if prefix:
        identity=fingerprint(prefix)
        if identity in target_ids:
            found[identity]=0
    if len(prefix)<3:
        for action in actions(2+len(prefix)):
            child=prefix+(action,)
            if legal_training_prefix(child,splits['held_semantic_ids']):
                for key,d in enumerate_paths(child).items():
                    found[key]=min(found.get(key,4),d+1)
    distances[prefix]=found
    return found
enumerate_paths(())
samples={}
for program in train:
    goal=fingerprint(program)
    for i,action in enumerate(program):
        prefix=program[:i]
        legal=[a for a in actions(2+i) if prefix+(a,) in distances]
        remaining=np.array([distances[prefix+(a,)].get(goal,4) for a in legal])
        labels=np.column_stack(([a==action for a in legal],remaining<4,remaining==remaining.min()))
        assert labels[:,0].sum()==1 and labels[legal.index(action),1] and remaining.min()<4
        samples[program,i]=(legal,labels)
labels=np.concatenate([v[1] for v in samples.values()])
(OUT/'labels.json').write_text(json.dumps(dict(prefixes=len(distances),training_states=len(samples),rows=len(labels),
                                     positive=labels.sum(axis=0).tolist()),indent=2))

class Guide:
    def __init__(self,seed):
        rng=np.random.default_rng(seed)
        self.weights=rng.normal(size=(8,48))
        self.bias=rng.normal(size=48)
        self.freq=FrequencyPrior(train)
        self.encodes=0
    def features(self,registers,candidates,desired):
        op,left,right=np.asarray(candidates).T
        regs=np.asarray(registers)
        w=self.weights
        inputs=(w[op]+self.bias+(len(regs)-2)*.5*w[7])[:,None,:]
        inputs=inputs+regs[left,:,None]*w[4]+(regs[right]*(op<2)[:,None])[:,:,None]*w[5]+desired[None,:,None]*w[6]
        h=np.tanh(inputs).mean(axis=1)
        return np.column_stack((h,np.ones(len(h))))
    def fit(self,seed):
        rng=np.random.default_rng([56149,seed])
        gram=np.eye(49)*.01
        rhs=np.zeros((49,3))
        for _ in range(16):
            for program in train:
                x=rng.uniform(-.75,.75,(16,2))
                desired=execute(program,x)
                regs=list(x.T)
                for i,(op,l,r) in enumerate(program):
                    candidates,y=samples[program,i]
                    h=self.features(regs,candidates,desired)
                    gram+=h.T@h
                    rhs+=h.T@y
                    regs.append(apply_native(op,regs[l],regs[r]))
        self.heads=np.linalg.solve(gram,rhs)
    def score(self,state,hidden):
        legal=actions(len(state.registers))
        scores=self.features(state.registers,legal,state.desired)@self.heads[:,self.column]
        p=np.exp((scores-scores.max())/.1)
        freq,_=self.freq.score(state,None)
        self.encodes+=1
        return dict(zip(legal,.5*p/p.sum()+.5*np.array([freq[a] for a in legal]))),None

for seed in (101,202,303):
    guide=Guide(seed)
    guide.fit(seed)
    np.savez(OUT/f'weights-{seed}.npz',w=guide.weights,b=guide.bias,heads=guide.heads)
    for column,mode in enumerate(('imitation','reachable','shortest')):
        guide.column=column
        records=[]
        for i,program in enumerate(splits['combinations']):
            x,q=coordinates(seed,1,i)
            budgets=search(x,execute(program,x),'neural',prior=guide)['budgets']
            for row in budgets.values():
                row['query_error']=float(np.max(np.abs(execute(row['nodes'],q,row['output_register'])-execute(program,q)))) if row['support_match'] else None
            records.append(dict(task=i,target=program,budgets=budgets))
        with (OUT/f'{mode}-{seed}.json').open('x') as f:
            json.dump(records,f)
