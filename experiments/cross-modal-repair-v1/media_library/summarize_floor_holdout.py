"""Summarize paired outcomes with recording as the resampling unit."""
import argparse
import json
from pathlib import Path

import numpy as np


def summarize(directory):
    manifest = json.loads((directory/'manifest.json').read_text())
    rows = json.loads((directory/'results.json').read_text())
    sources = [r for r in manifest if not r['silent']]
    by = {(r['scene'],r['adaptive']):r for r in rows}
    assert len(rows)==len(by)==4*len(sources)
    summary = []
    for clip in sources:
        pair = [r for r in rows if r['source']==clip['src_file']]
        assert len(pair)==4 and len({r['scene'] for r in pair})==2
        sums = []
        for adaptive in (False,True):
            g = [r for r in pair if r['adaptive']==adaptive]
            assert len(g)==2
            sums.append([sum(r['hits'][r['idx']][j] for r in g) for j in (0,1)]+
                        [sum(max(h[0] for h in r['hits']) for r in g)])
        summary.append(dict(clip=clip['filename'],category=clip['category'],baseline=sums[0],adaptive=sums[1]))
    deltas = np.array([r['adaptive'][0]-r['baseline'][0] for r in summary])
    rng = np.random.default_rng(1739)
    means = rng.choice(deltas,(20000,len(deltas)),replace=True).mean(1)
    result = dict(sources=summary,mean_difference_per_eight=float(deltas.mean()),
                  percentile95=np.quantile(means,[.025,.975]).tolist(),
                  wins=int(sum(deltas>0)),ties=int(sum(deltas==0)),losses=int(sum(deltas<0)),
                  columns=['10 Hz selected','25 Hz selected','10 Hz best available'])
    (directory/'summary.json').write_text(json.dumps(result,indent=2))
    print({k:v for k,v in result.items() if k!='sources'})
    for cat in ['all','rain','sea_waves','crackling_fire']:
        g = [r for r in summary if cat=='all' or r['category']==cat]
        print(cat,len(g),*[np.sum([r[k] for r in g],axis=0) for k in ('baseline','adaptive')])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    summarize(parser.parse_args().directory)
