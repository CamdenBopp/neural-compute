"""Keep the fitted candidates and queries fixed while adding a stationary null model."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import variable_acoustic_tracks as count


def run():
    out=Path(tempfile.mkdtemp(prefix='noise-null-',dir=count.audio.m.ROOT))
    locked=json.loads((count.audio.m.ROOT/'variable-audio-58ngl8sf/locked.json').read_text())
    plan=dict(seed=293058,tasks_per_count=16,counts=[0,1,4],snr_db=10,
              comparison='zero-only null vs better validation loss of zero and flat magnitude estimated by mean of 192 training values; identical positive-track fits, validation queries and penalty',
              primary='noise-only false positives, secondary false rejection of signal-bearing mixtures')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets=[]
    for i in range(3):
        with np.load(count.refine.div.SOURCE/f'{i}-image.npz') as f:
            nets.append(dict(f))
    rows=[]
    for n in plan['counts']:
        for task in range(16):
            r=count.episode(plan['seed'],n,task,nets[task%3],10)
            for arm in ['zero','stationary']:
                for policy,penalty in locked.items():
                    loss=np.array(r['loss'][policy])
                    if arm=='stationary':
                        loss[0]=min(loss[0],r['null_floor'][policy])
                    k=int(np.argmin(loss+penalty*np.arange(7)))
                    rows.append(dict(count=n,task=task,arm=arm,policy=policy,choice=k,hit=r['hit'][k]))
    (out/'results.json').write_text(json.dumps(rows))
    print(out)
    for policy in locked:
        for arm in ['zero','stationary']:
            g=[r for r in rows if r['arm']==arm and r['policy']==policy]
            print(policy,arm,[sum(r['choice']==0 for r in g if r['count']==n) for n in plan['counts']],sum(r['hit'] for r in g))


if __name__=='__main__':
    run()
