"""Fit a reusable displacement profile from raster lessons and test it on audio."""
from concurrent.futures import ProcessPoolExecutor
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np

from . import nonlinear_phase_transfer as base

audio = base.audio
GRID = np.linspace(0,1,129)
KNOTS = np.linspace(0,1,13)
SIZES = np.array([-32.,-16.,16.,32.])
SEEDS = (26087,26088)


def lessons():
    rng = np.random.default_rng(18140)
    axes = np.column_stack((np.ones(len(GRID)),GRID))
    raster_y = np.arange(96)[:,None]
    profiles = []
    shuffled = []
    for _ in range(128):
        endpoints = rng.uniform(30,64,2)
        strength = rng.choice([-1,1])*rng.uniform(7,18)
        center = endpoints[0]*(1-GRID)+endpoints[1]*GRID+strength*4*GRID*(1-GRID)
        img = np.rint(255*np.exp(-.5*((raster_y-center)/1.5)**2)).astype(np.uint8)
        path = (img*raster_y).sum(0)/img.sum(0)
        displacement = (path - axes@np.linalg.lstsq(axes,path,rcond=None)[0])/strength
        profiles.append(displacement)
        shuffled.append(rng.permutation(displacement))
    # Fixed triangular basis, with weights fitted only from raster displacements.
    basis = np.column_stack([np.interp(GRID,KNOTS,e) for e in np.eye(len(KNOTS))])
    weights = {name:np.linalg.lstsq(basis,np.mean(target,axis=0),rcond=None)[0]
               for name,target in [('visual',profiles),('shuffled',shuffled)]}
    exact = 4*GRID*(1-GRID)
    exact -= axes@np.linalg.lstsq(axes,exact,rcond=None)[0]
    return weights,{'visual':basis@weights['visual'],'shuffled':basis@weights['shuffled'],
                    'exact':exact,'translate':np.ones_like(GRID)}


def evaluate(job, observe=None):
    i,record,profiles = job
    rep = base.study.rep
    fit = base.study.verifier.fit
    noise = rep.rank.study.field.recorded(rep.data/record['filename'])
    nets = rep.prior.query.replicate.checkpoints()
    _,grid,_ = audio.spectrogram(np.ones(audio.RATE))
    lookup = {tuple(c):k for k,c in enumerate(grid)}
    time = np.arange(audio.RATE)/audio.RATE
    test = np.linspace(0,1,101)
    blocks = (np.arange(4)[:,None]*2000+1000)+np.arange(-128,128)
    results = []
    for s,seed in enumerate(SEEDS):
        for j,(layout,gaps) in enumerate(rep.prior.query.layouts.items()):
            scene = 3*i+j
            x,_,start,end = rep.rank.study.study.recording(seed,scene,40,pair_gaps=gaps)
            rng = np.random.default_rng([seed,scene,143])
            angles = rng.uniform(0,2*np.pi,(4,1))
            gain = rng.uniform(.5,1,(4,1))
            bends = rng.permutation([-32.,-32.,32.,32.])
            for kind in ('curved','linear'):
                _,cycles,_ = base.signal_state(time,start,end,bends,np.zeros(4),kind)
                truth = base.signal_state(test,start,end,bends,np.zeros(4),kind)[0]
                sound = (gain*np.sin(2*np.pi*cycles+angles)).sum(0)
                mix = sound+noise*np.sqrt((sound@sound)/(noise@noise))
                _,_,mag = audio.spectrogram(mix)
                y = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
                p = rep.rank.study.study.repair.build(x[:192],y[:192],nets[(i+s+j)%3],seed,scene)
                p = base.study.verifier.refit(p,x[:192],y[:192])
                ends = audio.LOW+audio.BAND*p[:,:2]
                q = x[192:288]
                line = ends[:,:1]+(ends[:,1:]-ends[:,:1])*q[:,0]
                ticks = blocks/audio.RATE
                linear_cycles = ends[:,0]*ticks[:,:,None]+np.diff(ends).ravel()*ticks[:,:,None]**2/2
                observation = {} if observe is None else dict(features=observe(x[:288],y[:288],p,profiles['visual']).tolist())
                arms = {}
                for name,profile in profiles.items():
                    bank = [profile]*4 if name!='mixed' else [profiles['translate']]*2+[profiles['visual']]*2
                    sizes = SIZES if name!='mixed' else np.array([-32.,32.,-32.,32.])
                    shapes = np.array([np.interp(q[:,0],GRID,curve) for curve in bank])
                    candidates = [(np.zeros(4),profile)]
                    for owner in range(4):
                        offsets = np.zeros((4,4))
                        offsets[:,owner] = sizes
                        freq = line+offsets[:,:,None]*shapes[:,None,:]
                        dist = abs(audio.LOW+audio.BAND*q[:,1]-freq)
                        fields = p[:,2,None]*np.interp(dist,fit.FREQ,fit.WINDOW_RESPONSE)
                        pred = np.sqrt((fields**2).sum(1))
                        pick = np.argmin(((pred-y[192:288])**2).mean(1))
                        candidates.append((offsets[pick],bank[pick]))
                    loss,hits = [],[]
                    for offset,curve in candidates:
                        integral = np.r_[0,np.cumsum((curve[:-1]+curve[1:])/2*np.diff(GRID))]
                        cycle_edit = np.interp(ticks,GRID,integral)
                        phase = 2*np.pi*(linear_cycles+cycle_edit[:,:,None]*offset)
                        design = np.concatenate([np.cos(phase),np.sin(phase)],axis=2)
                        e = []
                        for mat,wave in zip(design,mix[blocks],strict=True):
                            coef = np.linalg.lstsq(mat[:128],wave[:128],rcond=1e-5)[0]
                            e.append(np.mean((mat[128:]@coef-wave[128:])**2))
                        loss.append(e)
                        paths = ends[:,:1]+np.diff(ends)*test+offset[:,None]*np.interp(test,GRID,curve)
                        cost = abs(paths[:,None]-truth).mean(2)[np.arange(4),base.ORDERS]
                        hits.append([int((cost<=tol).sum(1).max()) for tol in (10,25)])
                    loss = np.array(loss)
                    best = np.argmin(loss.mean(1))
                    d = loss[0]-loss[best]
                    chosen = int(best if d.mean()>d.std(ddof=1)/2 else 0)
                    arms[name] = dict(selected=hits[chosen],ceiling=np.max(hits,axis=0).tolist(),base=hits[0],chosen=chosen)
                results.append(dict(source=record['src_file'],layout=layout,kind=kind,seed=seed,arms=arms,**observation))
    return results


def run(mixed=False):
    out = Path(tempfile.mkdtemp(prefix='visual-bend-',dir=base.prior.ROOT))
    plan = dict(primary='Curved foreground: visual vs translate and coordinate-shuffled visual at 10 Hz, exact centered bend as positive control. Linear specificity control. Source-paired.',
                supervision='128 rendered grayscale lines supply column centroids, signed lesson strengths and residuals after line removal. Fit 13 weights on linear interpolation basis. Audio supplies axis mapping, sizes and application; no audio training.',
                budget='One edit per component from four signed sizes (16 screened, 4 plus incumbent verified). Phase guard and 1024 PCM samples shared. Fixed foreground bend +/-32 Hz, two fresh seeds; repeated background recordings.',
                seeds=SEEDS,cohort='nomination-holdout-eeq6qh14')
    if mixed:
        plan['followup'] = 'Mixed vocabulary screens +/-32 Hz translations and +/-32 Hz visual bends per component, four candidates at the original cost. Added after the individual-arm results.'
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    weights,profiles = lessons()
    if mixed:
        profiles['mixed'] = profiles['visual']
    np.savez(out/'weights.npz',**weights)
    files = json.loads((base.prior.ROOT/plan['cohort']/'manifest.json').read_text())
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = [r for group in pool.map(evaluate,[(i,f,profiles) for i,f in enumerate(files)]) for r in group]
    assert len(rows)==len({(r['source'],r['layout'],r['kind'],r['seed']) for r in rows})==216
    (out/'results.json').write_text(json.dumps(rows))
    summary = {kind:{a:{m:np.sum([r['arms'][a][m] for r in rows if r['kind']==kind],axis=0).tolist()
                       for m in ('base','selected','ceiling')} for a in profiles} for kind in ('curved','linear')}
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out,summary)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mixed',action='store_true')
    run(parser.parse_args().mixed)
