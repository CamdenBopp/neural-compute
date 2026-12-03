"""Audit the chosen fits at a tighter tolerance than half the narrow pair spacing."""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from . import split_sweep_repair as study


def counts(tracks,start,end):
    t = np.linspace(0,1,101)
    truth = start[:,None]*(1-t)+end[:,None]*t
    pred = study.route.audio.LOW+study.route.audio.BAND*(tracks[:,:1]*(1-t)+tracks[:,1:2]*t)
    error = abs(pred[:,None]-truth[None,:]).mean(2)
    return [int(max(sum(error[np.arange(4),order]<=threshold)
                    for order in itertools.permutations(range(4)))) for threshold in (10,25)]


def audit(out):
    plan = json.loads((out/'protocol.json').read_text())
    data = json.loads((out/'results.json').read_text())
    rows = []
    nets = []
    for k in range(3):
        with np.load(study.route.base.refine.div.SOURCE/f'{k}-image.npz') as f:
            nets.append(dict(f))
    for (scene,gap),group in itertools.groupby(data,key=lambda r:(r['scene'],r['gap'])):
        x,y,start,end = study.recording(plan['seed'],scene,gap)
        p = study.repair.build(x[:192],y[:192],nets[scene%3],plan['seed'],scene)
        prior = counts(p,start,end)
        for row in group:
            chosen = counts(np.array(row['tracks']),start,end)
            assert prior[1]==row['hits'][0] and chosen[1]==row['hits'][row['chosen']]
            rows.append(dict(scene=scene,gap=gap,arm=row['arm'],prior10=prior[0],chosen10=chosen[0]))
    (out/'precision-audit.json').write_text(json.dumps(rows))
    for gap in plan['gaps_hz']:
        for arm in ('one-sided','joint'):
            g = [r for r in rows if (r['gap'],r['arm'])==(gap,arm)]
            print(gap,arm,sum(r['prior10'] for r in g),sum(r['chosen10'] for r in g))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    audit(parser.parse_args().directory)
