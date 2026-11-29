"""Replay serialized actions on independently reconstructed query examples."""
import json
from collections import Counter
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parent
original = root.parents[1] / 'exposure_training' / 'controlled-1'
actors = json.loads((original / 'plan.json').read_text())['actors']

def replay(actions, points):
    regs = [points[:, 0], points[:, 1]]
    for op, left, right in actions:
        if op == 5:
            return regs[left]
        if op == 4:
            assert len(regs) > 2
            regs.pop()
            continue
        a, b = regs[left], regs[right]
        if op == 0:
            value = (a + b) * .5
        elif op == 1:
            value = a * b
        elif op == 2:
            value = np.sin(a * np.pi)
        else:
            assert op == 3
            value = np.exp(-3 * (1+a))
        regs.append(value)
    return regs[-1] if len(regs) > 2 else regs[0]

rows = []
for actor in actors:
    data = json.loads((root / (actor['id'] + '.json')).read_text())
    old = json.loads((original / actor['id'] / 'complete.json').read_text())
    reference = [c for c in old['evaluation']['cases'] if c['mode']=='learned_stop' and c['family']=='combinations']
    cases = data['cases']
    assert {(c['task'], c['mode']) for c in cases} == {(i, m) for i in range(58) for m in ('final','oracle','shuffled')}
    assert len(cases) == 174
    counts = Counter()
    for c in cases:
        i, mode, actions = c['task'], c['mode'], c['actions']
        target = reference[i]['target_nodes']
        assert target == c['target'] and 1 <= len(actions) <= len(target)
        assert all(step[0] != 5 for step in actions[:-1])
        assert len(actions) == len(target) or actions[-1][0] == 5
        if mode == 'final':
            assert actions == reference[i]['actions'][:len(actions)]
        rng = np.random.default_rng([29001, actor['seed'], 1, i])
        rng.uniform(-.75, .75, (16, 2))
        points = rng.uniform(-.75, .75, (512, 2))
        for key, predicted, expected in [('first', actions[:1], target[:1]), ('final', actions, target)]:
            error = float(np.max(np.abs(replay(predicted, points) - replay(expected, points))))
            assert abs(error - c[key+'_error']) < 1e-12
            counts[mode+'_'+key] += int(error <= 1e-5)
    rows.append(dict(actor=actor['id'], **counts))
(root / 'audit.json').write_text(json.dumps(dict(replayed=len(rows)*174, actors=rows), indent=2)+'\n')
