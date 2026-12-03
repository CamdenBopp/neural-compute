"""Replay ranker decisions and summarize changes clustered by source recording."""
import argparse
import json
from pathlib import Path

import numpy as np


def audit(directory):
    train,test = [json.loads((directory/(name+'.json')).read_text()) for name in ('train','test')]
    assert len(train)==60 and len(test)==120
    assert not ({r['source'] for r in train} & {r['source'] for r in test})
    results = {}
    with np.load(directory/'weights.npz') as weights:
        for gap in (40,80):
            rows = [r for r in test if r['gap']==gap]
            paired = {}
            for r in rows:
                x = np.array(r['x'])
                c = r['choices']
                for arm,col in [('full',slice(None)),('geometry',slice(5,None)),('errors',slice(0,5))]:
                    assert c[arm]==int(np.argmax(x[:,col]@weights[arm]))
                delta = r['h'][c['full']][0]-r['h'][c['magnitude']][0]
                paired.setdefault(r['source'],[]).append(delta)
            assert len(paired)==30 and all(len(v)==2 for v in paired.values())
            d = np.array([sum(v) for v in paired.values()])
            boot = np.random.default_rng(163).choice(d,(20000,len(d))).mean(1)
            results[gap] = dict(totals={arm:np.sum([r['h'][r['choices'][arm]] for r in rows],axis=0).tolist()
                                        for arm in rows[0]['choices']},
                                upper10=sum(max(h[0] for h in r['h']) for r in rows),
                                wins=int(sum(d>0)),ties=int(sum(d==0)),losses=int(sum(d<0)),
                                mean_per_eight=float(d.mean()),percentile95=np.quantile(boot,[.025,.975]).tolist())
    (directory/'audit.json').write_text(json.dumps(results,indent=2))
    print(results)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    audit(parser.parse_args().directory)
