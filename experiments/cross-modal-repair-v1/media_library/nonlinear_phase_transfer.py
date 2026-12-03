"""Stress test frozen linear-track verification under curvature and silence."""
from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
import json
from pathlib import Path
import tempfile

import numpy as np

from . import phase_track_verifier as prior

study = prior.study
audio = study.audio
KINDS = ('linear','curved','interrupted')
SEEDS = (731092,731093)
ORDERS = np.array(list(permutations(range(4))))


def signal_state(t, start, end, bends, gaps, kind):
    time = t[None,:]
    bend = bends[:,None] if kind=='curved' else np.zeros((4,1))
    hz = start[:,None]+(end-start)[:,None]*time + 4*bend*time*(1-time)
    cycles = start[:,None]*time + (end-start)[:,None]*time**2/2 + bend*(2*time**2-4*time**3/3)
    amplitude = np.ones_like(hz)
    if kind=='interrupted':
        edge = np.clip((abs(time-gaps[:,None])-.085)/.015,0,1)
        amplitude = .5-.5*np.cos(np.pi*edge)
    return hz,cycles,amplitude


def matches(p,t,truth,active):
    paths = audio.LOW+audio.BAND*((1-t)*p[:,:1]+t*p[:,1:2])
    cost = (abs(paths[:,None]-truth)*active).sum(2)/active.sum(1)
    paired = cost[np.arange(4),ORDERS]
    return [int((paired<=tol).sum(1).max()) for tol in (10,25)]


def evaluate(job):
    i,record = job
    rep = study.rep
    nets = rep.prior.query.replicate.checkpoints()
    background = rep.rank.study.field.recorded(rep.data/record['filename'])
    _,grid,_ = audio.spectrogram(np.ones(audio.RATE))
    lookup = {tuple(c):idx for idx,c in enumerate(grid)}
    time = np.arange(audio.RATE)/audio.RATE
    t_metric = np.linspace(0,1,101)
    indices = (np.arange(4)[:,None]*2000+1000)+np.arange(-128,128)
    results = []
    for s,seed in enumerate(SEEDS):
        for j,(layout,pattern) in enumerate(rep.prior.query.layouts.items()):
            scene = 3*i+j
            x,_,start,end = rep.rank.study.study.recording(seed,scene,40,pair_gaps=pattern)
            rng = np.random.default_rng([seed,scene,143])
            angles = rng.uniform(0,2*np.pi,(4,1))
            gain = rng.uniform(.5,1,(4,1))
            bends = rng.permutation([-32.,-32.,32.,32.])
            gaps = rng.permutation([.125,.375,.625,.875])
            for kind in KINDS:
                _,cycles,amp = signal_state(time,start,end,bends,gaps,kind)
                sound = (gain*amp*np.sin(2*np.pi*cycles+angles)).sum(0)
                mixture = sound+background*np.sqrt((sound@sound)/(background@background))
                _,_,mag = audio.spectrogram(mixture)
                y = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
                tracks = rep.rank.study.study.repair.build(x[:192],y[:192],nets[(i+s+j)%3],seed,scene)
                pool = study.verifier.study.trials(study.verifier.refit(tracks,x[:192],y[:192]))
                ids = np.r_[0,prior.local.nominate(x[192:288],y[192:288],pool)['per_component']]
                loss = np.array([prior.block_scores(pool[k],indices,mixture) for k in ids])
                truth,_,strength = signal_state(t_metric,start,end,bends,gaps,kind)
                hits = np.array([matches(pool[k],t_metric,truth,strength>.5) for k in ids])
                outcome = {'incumbent':hits[0].tolist(),'ceiling':hits.max(0).tolist()}
                choices = {}
                for col,arm in enumerate(('phase','magnitude')):
                    error = loss[:,:,col]
                    best = np.argmin(error.mean(1))
                    delta = error[0]-error[best]
                    winner = int(best if delta.mean()>delta.std(ddof=1)/2 else 0)
                    choices[arm] = winner
                    outcome[arm] = hits[winner].tolist()
                results.append(dict(source=record['src_file'],seed=seed,layout=layout,kind=kind,
                                    ids=ids.tolist(),hits=hits.tolist(),scores=loss.tolist(),choices=choices,outcome=outcome))
    return results


def run():
    out = Path(tempfile.mkdtemp(prefix='nonlinear-phase-',dir=prior.ROOT))
    protocol = dict(seeds=SEEDS,cohort='nomination-holdout-eeq6qh14',primary='Within each mismatch condition compare guarded phase vs magnitude 10 Hz matches on identical component-diverse shortlists. Linear serves as a paired control; compare each gain to the control.',
                    construction='Same endpoints, amplitudes, phases, probes and negative/positive curvature assignment across conditions. Curved adds 4*b*t*(1-t) Hz with b=+/-32 Hz; interrupted separately mutes each track around one distinct verifier block for 170 ms plus two 15 ms fades. Scale backgrounds to 0 dB independently per condition. Frozen linear fitter and verifier. Score on 101 ground truth coordinates where each track envelope exceeds 0.5.',
                    secondary='25 Hz, incumbent and ceiling. Checkpoint rotates by source, seed and layout. Eighteen previously used recording sources, fresh mixtures.')
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2))
    files = json.loads((prior.ROOT/protocol['cohort']/'manifest.json').read_text())
    with ProcessPoolExecutor(max_workers=4) as workers:
        rows = [r for group in workers.map(evaluate,enumerate(files)) for r in group]
    assert len(rows)==len({(r['source'],r['seed'],r['layout'],r['kind']) for r in rows})==324
    (out/'results.json').write_text(json.dumps(rows))
    summary = {}
    for kind in KINDS:
        group = [r for r in rows if r['kind']==kind]
        summary[kind] = {arm:np.sum([r['outcome'][arm] for r in group],axis=0).tolist() for arm in group[0]['outcome']}
        summary[kind]['source_gain'] = {s:sum(r['outcome']['phase'][0]-r['outcome']['magnitude'][0] for r in group if r['source']==s) for s in sorted({r['source'] for r in group})}
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out,summary)


if __name__=='__main__':
    run()
