"""Prospective fresh-seed comparison of low-displacement windows and ungated bends."""
import json
from pathlib import Path
import tempfile

import numpy as np
from . import bend_listening_windows as study

ROOT=study.ROOT


def diagnose(ends,obs,truth,active,profile,mix,original):
    """Keep owner and action fixed; vary bend windows or accept selected bends unconditionally. Translations retain the ordinary guard."""
    d=study.listen(ends,obs,truth,active,profile,mix,original)
    w=diagnose.weights
    if w is None:
        with np.load(study.family.CHECKPOINT) as f:
            w=f['trained']/f['scale']
        diagnose.weights=w
    owner=int((np.asarray(original['x'])@w).argmax())
    action=d['actions'][owner]
    t=np.linspace(0,1,101)
    trial=ends[:,:1]+np.diff(ends)*t
    trial[owner]+=study.family.FEATURES.edits(t,profile)[action]
    cost=(abs(trial[:,None]-truth)*active).sum(2)/active.sum(1)
    assigned=cost[np.arange(4),study.family.signal.ORDERS]
    edit=np.array([(assigned<=tol).sum(1).max() for tol in (10,25)])
    gates={m:v[owner] for m,v in d['window_gates'].items()}
    gates['allow_bend']=action>=3 or gates['fixed']
    outcome={m:(edit.tolist() if yes else original['base']) for m,yes in gates.items()}
    assert np.array_equal(np.asarray(outcome['fixed'])-original['base'],original['gain'][owner])
    return dict(window_result=outcome,bend=action>=3,accepted=gates)


diagnose.weights=None


def run():
    out=Path(tempfile.mkdtemp(prefix='replicate-listening-',dir=ROOT))
    plan=dict(primary='Two fresh mixture seeds on same 45 original backgrounds. Frozen low-displacement schedule vs fixed windows on curved 10 Hz recovery in each cohort. Secondary: high schedule, unconditionally accept nominated bends, straight and interrupted controls. Translations retain fixed verification.')
    seeds=(49301,49302)
    (out/'protocol.json').write_text(json.dumps(dict(**plan,seeds=seeds),indent=2))
    archive=study.family.run(diagnose,seeds=seeds)
    rows=json.loads((archive/'results.json').read_text())
    summary={}
    for cohort in study.family.COHORTS:
        summary[cohort]={}
        for kind in study.family.signal.KINDS:
            group=[r for r in rows if r['kind']==kind and r['cohort']==cohort]
            summary[cohort][kind]={k:np.sum([r['window_result'][k] for r in group],axis=0).tolist() for k in group[0]['window_result']}
    (out/'summary.json').write_text(json.dumps(dict(archive=archive.name,totals=summary),indent=2))
    print(out,summary)


if __name__=='__main__':
    run()
