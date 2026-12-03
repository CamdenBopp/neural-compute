"""Decompose the loss of one-edit opportunities on curved foregrounds."""
import json
from pathlib import Path
import tempfile

import numpy as np
from . import one_check_family_shift as prior

ROOT=prior.ROOT


def diagnose(ends,obs,truth,active,profile,mix,original):
    """Enumerate all 16 owner-action pairs, scoring before and after the frozen phase guard, under the existing 10 and 25 Hz whole-scene matching rule."""
    ids=np.arange(4)
    t=np.linspace(0,1,101)
    paths=ends[:,:1]+np.diff(ends)*t
    edits=prior.FEATURES.edits(t,profile)
    delta=np.zeros((4,4,2),int)
    evidence=[]
    for j in range(1,5):
        evidence.append(prior.router.prior.experiment.waveform_features(ends,np.full(4,j),profile,mix))
        for i in ids:
            trial=paths.copy()
            trial[i]+=edits[j]
            cost=(abs(trial[:,None]-truth)*active).sum(2)/active.sum(1)
            assigned=cost[ids,prior.signal.ORDERS]
            delta[i,j-1]=[(assigned<=tol).sum(1).max()-original['base'][k] for k,tol in enumerate((10,25))]
    gate=np.stack(evidence,axis=1)[:,:,-1]>0
    action=np.array(original['actions'])-1
    accepted=delta*gate[:,:,None]
    np.testing.assert_array_equal(accepted[ids,action],original['gain'])
    return dict(raw=delta.tolist(),gate=gate.tolist(),action=action.tolist(),obs=obs.tolist())


def run():
    out=Path(tempfile.mkdtemp(prefix='curved-repair-audit-',dir=ROOT))
    plan=dict(primary='10 Hz single-edit ceiling with optional keep: all 16 unguarded, four visual proposals unguarded, four visual proposals guarded, selected router. Report stage losses per shape and cohort.',
              secondary='Alternate order: guard all 16 then apply visual nomination. Count useful shifts and bends. Full enumeration for diagnosis only. No new labels or observations enter router.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    archive=prior.run(diagnose)
    rows=json.loads((archive/'results.json').read_text())
    summary={}
    for c in prior.COHORTS:
        summary[c]={}
        for kind in prior.signal.KINDS:
            totals={}
            for r in rows:
                if r['cohort']!=c or r['kind']!=kind:continue
                raw=np.asarray(r['raw'])[:,:,0]
                gated=raw*np.array(r['gate'])
                index=(np.arange(4),r['action'])
                def ceiling(values):
                    return int(max(0,values.max()))
                stats=dict(untouched=0,full=ceiling(raw),visual_raw=ceiling(raw[index]),full_guard=ceiling(gated),
                           visual_guard=ceiling(gated[index]),trained=r['selected']['trained'][0],
                           shift_only=ceiling(raw[:,:2]),bend_only=ceiling(raw[:,2:]))
                for name,gain in stats.items():
                    totals[name]=totals.get(name,0)+gain+r['base'][0]
            summary[c][kind]=totals
    (out/'summary.json').write_text(json.dumps(dict(archive=archive.name,totals=summary),indent=2))
    print(out,summary)


if __name__=='__main__':
    run()
