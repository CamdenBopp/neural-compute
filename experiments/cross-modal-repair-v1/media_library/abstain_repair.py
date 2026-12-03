"""Source-disjoint calibration of a keep decision for a frozen visual classifier."""
import json
import tempfile
from pathlib import Path

import numpy as np
from . import factorial_repair_routing as prior


def inputs(rows,visual,templates):
    x=np.array([r['features'] for r in rows])
    y=np.array([r['label'] for r in rows])
    mean,scale,w,bias=visual
    z=np.column_stack((x/16,(x/16)**2))
    scores=(z-mean)/scale@w+bias
    action=scores.argmax(1)
    assert np.array_equal(action,[r['choices']['visual'] for r in rows])
    best=action[:,None]
    margin=np.take_along_axis(scores,best,axis=1)[:,0]-scores[:,0]
    mse=((x[:,None]-templates)**2).mean(2)
    template_gain=(mse[:,0]-np.take_along_axis(mse,best,axis=1)[:,0])/256
    sorted_scores=np.sort(scores,axis=1)
    features=np.column_stack((margin,sorted_scores[:,-1]-sorted_scores[:,-2],template_gain,
                              mse.min(1)/256,x.std(1)/16,np.abs(np.diff(x)).mean(1)/16))
    return y,action,features


def threshold(scores,y,actions):
    correct=(actions==y)&(y!=0)
    # Highest observed threshold still retaining >=90% of previously correct repairs.
    return np.sort(scores[correct])[int(.1*correct.sum())]


def stats(y,choices):
    return [int(np.sum((choices==0)&(y==0))),int(np.sum((choices==y)&(y!=0)))]


def run():
    out=Path(tempfile.mkdtemp(prefix='abstain-repair-',dir=prior.ROOT))
    protocol=dict(primary='On fresh 30-source cohort preserve more clean tracks than original while retaining >=90% of its correct damaged repairs. Compare learned gate with score margin calibrated to the same validation target.',
                  development='18-source archived cohort, seeded partition of 9 fit and 9 calibration sources. Gate predicts utility +1 for correct proposed edit, -1 for editing a clean track, 0 otherwise. Fit on nonzero proposals only, 6 standardized features, ridge 0.03*N. Thresholds chosen only on calibration sources.',
                  tests='First check archived 27-source cohort, primary fresh 30-source environmental cohort with new scene seeds. All sources disjoint; keep original signed action or abstain. Gates use labeled audio outcomes in development. Template baseline does not use these labels.')
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2))
    dev=prior.ROOT/'factorial-routing-tkhgdgli'
    rows=json.loads((dev/'results.json').read_text())
    with np.load(dev/'weights.npz') as f:
        visual=[f['visual'+str(i)] for i in range(4)]
    templates=prior.edits(prior.TIMES,prior.study.lessons()[1]['visual'])
    ids=np.random.default_rng(26009).permutation(sorted({r['source'] for r in rows}))
    train,cal=[[r for r in rows if r['source'] in group] for group in (ids[:9],ids[9:])]
    y,a,x=inputs(train,visual,templates)
    y,a,x=y[a!=0],a[a!=0],x[a!=0]
    reward=(a==y).astype(float)-(y==0)
    mean=x.mean(0); scale=np.maximum(x.std(0),1e-8)
    z=(x-mean)/scale
    w=np.linalg.solve(z.T@z+.03*len(x)*np.eye(z.shape[1]),z.T@(reward-reward.mean()))
    def learned(data):
        return ((data-mean)/scale)@w+reward.mean()
    cy,ca,cx=inputs(cal,visual,templates)
    margin_cut=threshold(cx[:,0],cy,ca)
    learned_cut=threshold(learned(cx),cy,ca)
    np.savez(out/'weights.npz',mean=mean,scale=scale,w=w,bias=reward.mean(),margin_cut=margin_cut,learned_cut=learned_cut)
    fresh=prior.run(cohort='floor-holdout-hghul_du',seeds=(50493,50494))
    splits={'calibration':cal,'archived':json.loads((prior.ROOT/'factorial-routing-9os4mjkk/results.json').read_text()),
            'fresh':json.loads((fresh/'results.json').read_text())}
    seen=set(ids[:9]); summary={}; bysource={}
    for split,group in splits.items():
        keys={r['source'] for r in group}
        assert seen.isdisjoint(keys)
        seen.update(keys)
        y,a,x=inputs(group,visual,templates)
        predictions=dict(original=a,template=np.array([r['choices']['template'] for r in group]),margin=np.where(x[:,0]>=margin_cut,a,0),
                         learned=np.where(learned(x)>=learned_cut,a,0))
        summary[split]={k:stats(y,v) for k,v in predictions.items()}
        g=np.array([r['source'] for r in group])
        bysource[split]={s:{k:stats(y[g==s],v[g==s]) for k,v in predictions.items()} for s in sorted(keys)}
    (out/'summary.json').write_text(json.dumps(dict(fresh=fresh.name,columns=['clean_preserved','damaged_correct'],scores=summary),indent=2))
    (out/'sources.json').write_text(json.dumps(bysource,indent=2))
    print(out,summary)


if __name__=='__main__':
    run()
