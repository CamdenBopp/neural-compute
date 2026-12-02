"""Apply frozen clean-mixture count penalties to noisy mixtures and noise alone."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import variable_acoustic_tracks as count


def run():
    out=Path(tempfile.mkdtemp(prefix='noisy-count-',dir=count.audio.m.ROOT))
    source='variable-audio-58ngl8sf'
    locked=json.loads((count.audio.m.ROOT/source/'locked.json').read_text())
    plan=dict(seed=645823,penalty_source=source,penalties=locked,counts=[0,1,4,6],per_count=8,
              conditions=['clean','10 dB SNR'],noise='independent white Gaussian waveform noise; empty uses reference RMS .5 before scaling',
              primary='empty cases assigned spurious tracks and paired changes in F1 at fixed clean penalties, per-recording spectral peak normalization')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    nets=[]
    for i in range(3):
        with np.load(count.refine.div.SOURCE/f'{i}-image.npz') as f:
            nets.append(dict(f))
    results=[]
    for snr in [None,10]:
        fits=[count.episode(plan['seed'],n,i,nets[i%3],snr) for n in plan['counts'] for i in range(8)]
        for policy in locked:
            for row in count.scores(fits,policy,locked[policy]):
                results.append(dict(snr_db=snr,policy=policy,**row))
    (out/'results.json').write_text(json.dumps(results))
    print(out)
    for snr in [None,10]:
        for policy in locked:
            g=[r for r in results if r['snr_db']==snr and r['policy']==policy]
            print(snr,policy,sum(r['choice']>0 for r in g if r['count']==0),
                  sum(r['choice'] for r in g if r['count']==0),np.mean([r['f1'] for r in g if r['count']>0]))


if __name__=='__main__':
    run()
