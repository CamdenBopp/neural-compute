"""Does timing a waveform check to a proposed bend help verification?"""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import one_check_family_shift as family

ROOT = family.ROOT
MODES = ('fixed','high','low')


def windows(profile, mode):
    offsets = np.arange(-128,128)
    blocks = []
    for quarter in range(4):
        centers = 2000*quarter+np.array([128,346,564,782,1000,1218,1436,1654,1872])
        blocks_at = centers[:,None]+offsets
        difference = np.interp(blocks_at/8000,family.FEATURES.study.GRID,profile)
        rms = np.sqrt(np.mean(difference**2,axis=1))
        pick = {'fixed':4,'high':rms.argmax(),'low':rms.argmin()}[mode]
        blocks.append(blocks_at[pick])
    out = np.asarray(blocks)
    assert len(np.unique(out))==1024 and out.min()>=0 and out.max()<8000
    return out


def listen(ends,obs,truth,active,profile,mix,original):
    """Retain midpoint windows for translations, compare fixed, max-RMS and min-RMS displacement windows for bends at identical sample budgets."""
    actions = np.asarray(original['actions'])
    fixed = np.asarray(original['passed'])
    gates = {'fixed': fixed.tolist()}
    for mode in ('high','low'):
        ix = windows(profile,mode)
        score = family.router.prior.experiment.waveform_features(ends,actions,profile,mix,indices=ix)[:,-1]
        gates[mode] = np.where(actions>=3,score>0,fixed).tolist()
    return dict(window_gates=gates,actions=actions.tolist())


def run():
    out = Path(tempfile.mkdtemp(prefix='bend-listening-',dir=ROOT))
    ref = ROOT/'curved-repair-audit-7pm9ljrg'
    plan = dict(primary='On curved signals, keep the same visually proposed edits and frozen owner; compare guarded selected 10 Hz matches for high-displacement versus fixed windows. Separately compare best surviving proposal across owners.',
                controls='One 256-sample block per quarter; maximize or minimize RMS displacement over nine predetermined centers per quarter. For a translation all blocks have equal displacement and use the usual midpoint. Window selection sees only the learned profile. Two cohorts, linear/interrupted controls, same 1024 samples by count per policy.',
                replay=ref.name)
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    replay = family.run(listen)
    prior_dir = json.loads((ref/'summary.json').read_text())['archive']
    key = lambda r:(r['source'],r['seed'],r['kind'],r['layout'])
    old = {key(r):r for r in json.loads((ROOT/prior_dir/'results.json').read_text())}
    archive = json.loads((replay/'results.json').read_text())
    with np.load(family.CHECKPOINT) as f:
        w = f['trained']/f['scale']
    records = []
    for r in archive:
        reference = old[key(r)]
        actions = np.asarray(r['actions'])-1
        assert np.array_equal(actions,reference['action'])
        owners = np.arange(4)
        raw = np.asarray(reference['raw'])[owners,actions]
        assert np.array_equal(np.asarray(reference['gate'])[owners,actions],r['window_gates']['fixed'])
        owner = int((np.array(r['features'])@w).argmax())
        arms = {}
        for name,gates in r['window_gates'].items():
            gains = raw*np.array(gates)[:,None]
            arms[name] = dict(selected=(r['base']+gains[owner]).tolist(),
                              ceiling=(r['base']+np.maximum(0,gains.max(0))).tolist(),
                              selected_gate=bool(gates[owner]))
        np.testing.assert_array_equal(np.array(arms['fixed']['selected'])-r['base'],r['selected']['trained'])
        records.append(dict(source=r['source'],seed=r['seed'],kind=r['kind'],cohort=r['cohort'],layout=r['layout'],owner=owner,action=int(actions[owner]+1),arms=arms))
    summary={}
    for cohort in family.COHORTS:
        summary[cohort]={}
        for kind in family.signal.KINDS:
            group=[r for r in records if r['kind']==kind and r['cohort']==cohort]
            summary[cohort][kind]={m:{k:np.sum([r['arms'][m][k] for r in group],axis=0).tolist() for k in ('selected','ceiling')} for m in MODES}
    (out/'results.json').write_text(json.dumps(records))
    (out/'summary.json').write_text(json.dumps(dict(replay=replay.name,totals=summary),indent=2))
    print(out,summary)


if __name__=='__main__':
    run()
