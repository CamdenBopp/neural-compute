"""Learn when to relax the waveform gate from pre-verification scene features."""
import json
from pathlib import Path
import tempfile

import numpy as np
from . import bend_threshold_audit as audit

ROOT = audit.ROOT
COHORTS = tuple(audit.family.COHORTS)


def features(row):
    tracks = np.asarray(row['features'])
    return np.concatenate([tracks.mean(0), tracks.std(0)])


def fit(rows):
    x = np.stack([features(r) for r in rows])
    y = np.array([r['kind']=='curved' for r in rows],float)
    # Balance the two classes, since two of the three generators are noncurved.
    weight = np.where(y>0,.5/y.mean(),.5/(1-y.mean()))
    mean = np.average(x,axis=0,weights=weight)
    scale = np.maximum(np.sqrt(np.average((x-mean)**2,axis=0,weights=weight)),1e-6)
    z = (x-mean)/scale
    matrix = z.T*weight
    w = np.linalg.solve(matrix@z+.05*len(x)*np.eye(x.shape[1]),matrix@(y-.5))
    return mean,scale,w


def score(test,models):
    outcomes = []
    for r in test:
        mean,scale,w = models[r['cohort']]
        curved = bool(((features(r)-mean)/scale)@w>0)
        d = r['decisions']
        gates = {'guard':d['guard'],'relaxed':d['mean'],
                 'adaptive':d['mean'] if curved else d['guard'],
                 'known_family':d['mean'] if r['kind']=='curved' else d['guard']}
        hits = {k:(np.asarray(r['base'])+np.asarray(r['raw'])*v).tolist() for k,v in gates.items()}
        outcomes.append(dict(source=r['source'],kind=r['kind'],seed=r['seed'],layout=r['layout'],cohort=r['cohort'],
                             predicted_curve=curved,switchable=d['guard']!=d['mean'],hits=hits))
    return outcomes


def summarize(rows):
    summary = {}
    for kind in ('all',*audit.family.signal.KINDS):
        group = [r for r in rows if kind=='all' or r['kind']==kind]
        totals = {k:np.sum([r['hits'][k] for r in group],axis=0).tolist() for k in group[0]['hits']}
        totals.update(scenes=len(group),flagged=sum(r['predicted_curve'] for r in group),
                      switchable=sum(r['switchable'] for r in group))
        summary[kind] = totals
    return summary


def run():
    out = Path(tempfile.mkdtemp(prefix='context-bend-threshold-',dir=ROOT))
    plan = dict(primary='Joint 10 Hz total over three equally weighted foreground families on newly generated seeds: adaptive threshold vs both fixed thresholds. Report every family. Known-family comparator isolates classification error.',
                learning='For each evaluation cohort train one balanced ridge curvature classifier on the opposite source cohort from replay seeds 49301/49302. Mean and standard deviation of ten strip-derived features over four components. Fixed 0.05 ridge penalty, predicted probability boundary 0.5. Relax only predicted-curved bends with positive waveform gain.',
                check='Evaluate archived seeds 84207/84208 and prospective seeds 58631/58632 without changing weights or policy. Synthetic labels in training only, except evaluation oracle. Same previously used real backgrounds.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    parent = ROOT/'bend-threshold-h55tv609'
    def load(split):
        return json.loads((ROOT/(parent/(split+'-archive.txt')).read_text().strip()/'results.json').read_text())
    train = load('replay')
    models = {c:fit([r for r in train if r['cohort']!=c]) for c in COHORTS}
    np.savez(out/'weights.npz',**{c+str(i):a for c,m in models.items() for i,a in enumerate(m)})
    archived = load('fresh')
    new = audit.family.run(audit.diagnose,seeds=(58631,58632))
    summary = {'prospective_archive':new.name}
    for split,test in [('archived',archived),('prospective',json.loads((new/'results.json').read_text()))]:
        assert len(test)==810 and {r['seed'] for r in test}.isdisjoint(r['seed'] for r in train)
        for c in COHORTS:
            assert {r['source'] for r in test if r['cohort']==c}.isdisjoint(r['source'] for r in train if r['cohort']!=c)
        rows = score(test,models)
        summary[split] = summarize(rows)
        (out/(split+'.json')).write_text(json.dumps(rows))
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out,summary,flush=True)


if __name__=='__main__':
    run()
