"""Measure the visual proposal's value at a matched one-edit verification budget."""
import itertools
import json
from pathlib import Path
import tempfile

import numpy as np

from . import consequence_gate as experiment

study=experiment.study
prior=study.prior
ROOT=study.ROOT


def compare(ends,obs,visual,truth,profile,mix):
    n=len(visual)
    owners=np.arange(n)
    active=visual!=0
    verdict=np.zeros((n,5),bool)
    strength=np.zeros((n,5))
    for a in range(1,5):
        score=experiment.waveform_features(ends,np.full(n,a),profile,mix)[:,-1]
        verdict[:,a]=score>0
        strength[:,a]=score
    E=prior.edits(prior.TIMES,profile)
    template=1+np.argmin(((obs[:,None]-E[1:])**2).mean(2),axis=1)
    # Exhaustive enumeration only evaluates the expectation over random policies.
    combos=np.array(list(itertools.product(range(1,5),repeat=n)))
    flip=np.array([0,2,1,4,3])
    same_family=np.array(list(itertools.product(*[(a,flip[a]) for a in visual])))
    policies={'visual':visual[None,:],'template':np.where(active,template,0)[None,:],
              'opposite':flip[visual][None,:],'random_sign':same_family,
              'random_edit':np.where(active,combos,0),
              'four_checks':np.where(active,strength[:,1:].argmax(1)+1,0)[None,:]}
    t=np.linspace(0,1,101)
    paths=ends[:,:1]+np.diff(ends)*t
    edits=prior.edits(t,profile)
    dist=abs((paths[:,None,:]+edits[None,:,:])[:,:,None,:]-truth).mean(3)
    metrics={}
    for arm,picks in policies.items():
        accepted=np.where(verdict[owners,picks],picks,0)
        costs=dist[owners,accepted][:,owners,study.ORDERS]
        hits=[float((costs<=tol).sum(2).max(1).mean()) for tol in (10,25)]
        metrics[arm]=hits+[float((accepted!=0).sum(1).mean())]
    return metrics


def run():
    out=Path(tempfile.mkdtemp(prefix='phase-proposal-controls-',dir=ROOT))
    plan=dict(primary='Visual proposals vs exact uniform signed-edit expectation, guarded phase scoring, 10 Hz. Shifted and third cohorts are primary; environmental was used for previous consequence fitting. Nothing trained here.',
              matched='All matched arms propose one action on exactly the components selected by visual classifier. Compare exact random sign within same operation family, opposite direction and nearest nonzero template. Keep iff fixed phase guard accepts.',
              extra='Best guard score of all four signed actions is explicitly a higher-cost reference. No control isolates the visual model decision to propose any edit on a given component.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    archive=study.run(proposal_test=compare)
    rows=json.loads((archive/'results.json').read_text())
    summary={}
    for c in ('shifted','third','environmental'):
        g=[r for r in rows if r['cohort']==c]
        summary[c]={k:np.sum([r['proposal_test'][k] for r in g],axis=0).tolist() for k in g[0]['proposal_test']}
    previous=json.loads((ROOT/'consequence-gate-vxawkn0n/summary.json').read_text())
    for c in ('shifted','third'):
        assert summary[c]['visual']==previous['totals'][c]['phase_rule']
    (out/'summary.json').write_text(json.dumps(dict(archive=archive.name,columns=['10Hz','25Hz','accepted'],totals=summary),indent=2))
    print(out,summary)


if __name__=='__main__':
    run()
