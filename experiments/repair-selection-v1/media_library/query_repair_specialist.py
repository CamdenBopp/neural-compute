"""Compare one targeted waveform excerpt with an equal-cost random excerpt."""
import concurrent.futures
import json
from pathlib import Path
import tempfile

import numpy as np

from . import replicate_layout_selector as replicate

rank = replicate.rank
audio = rank.audio
seed = 276490
layouts = {'parallel':(40,40),'offcenter':(-32,96),'near':(8,72)}
frames = np.array([10,50,90,135,175,220])


def chunk(indices):
    nets = replicate.checkpoints()
    base = replicate.root/'layout-replication-droy399x'
    weights = {}
    for s in replicate.seeds:
        with np.load(base/f'{s}.npz') as f:
            weights[s] = dict(f)
    files = json.loads((replicate.root/'floor-holdout-hghul_du/manifest.json').read_text())
    rows = []
    for i in indices:
        noise = rank.study.field.recorded(rank.study.field.DATA/files[i]['filename'])
        for scene in (2*i,2*i+1):
            for layout,gaps in layouts.items():
                _,_,start,end,sound = rank.study.study.recording(seed,scene,40,include_waveform=True,
                                                                pair_gaps=gaps[::-1] if scene%2 else gaps)
                mix = sound+noise*np.sqrt((sound@sound)/(noise@noise))
                _,coords,mag = audio.spectrogram(mix,normalize=False)
                bins = len(np.unique(coords[:,1]))
                frame_id = np.arange(len(coords))//bins
                allowed = np.all(abs(frame_id[:,None]-frames)*audio.HOP>=audio.WINDOW,axis=1)
                rng = np.random.default_rng([seed,scene,781])
                ids = rng.choice(np.flatnonzero(allowed),288,replace=False)
                scale = mag[ids[:192]].max()
                x = coords[ids]
                y = np.rint(255*mag[ids]/scale)/255
                bank,_ = rank.study.estimate(x[:192],y[:192],x[192:],y[192:],nets[scene%3],seed,scene,True)
                features = rank.features(bank,x[192:],y[192:])
                hits = [rank.study.floor.pipeline.experiment.prior.precision.counts(p,start,end) for p in bank]
                fit = rank.study.study.route.fit
                residual = np.maximum(y[:192]**2-fit.predict(x[:192],bank[0],'rss')**2,0)
                test_ids = (frames[:,None]*bins+np.arange(bins)).ravel()
                z = coords[test_ids]
                bg = rank.study.floor.floor_power(x[:192],residual,z)
                predict = np.array([np.sqrt(fit.predict(z,p,'rss')**2+bg).reshape(len(frames),bins) for p in bank])
                observed = (np.rint(255*mag[test_ids]/scale)/255).reshape(len(frames),bins)
                # Offline evaluation of all six random actions gives exact expected single-query performance.
                losses = np.mean((predict-observed)**2,axis=2)
                for s,w in weights.items():
                    a,b = [int(np.argmax(features@w[name])) for name in ('parallel','balanced')]
                    disagreement = np.mean((predict[a]-predict[b])**2,axis=1)
                    frame = int(np.argmax(disagreement))
                    win = losses[b]<losses[a]
                    rows.append(dict(scene=scene,source=files[i]['src_file'],layout=layout,seed=s,
                                     default=hits[a],specialist=hits[b],different=a!=b,
                                     frame=int(frames[frame]),override=bool(win[frame]),random_switch=float(win.mean())))
    return rows


def run():
    out = Path(tempfile.mkdtemp(prefix='query-specialist-',dir=replicate.root))
    plan=dict(seed=seed,train_seeds=replicate.seeds,primary='targeted vs uniform random window on off-center layouts, 10 Hz matches; compare with default and unconditional balanced',
              design='one 192-sample window at 8 kHz per candidate-index disagreement; choose maximal mean squared forecast difference over 129 spectral bins. Compare magnitude error with fitted background restored. Otherwise keep default; ties keep default.',
              controls='all six eligible windows have disjoint raw samples from every fit and initial validation window; normalize by peak of 192 fit magnitudes only. All random actions enumerated offline for expected single-query score.',
              frames=frames.tolist(),candidate_windows=6,mixtures=60,layouts=list(layouts),backgrounds='previous 30 evaluation sources; fresh sweep and observation seed')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    with concurrent.futures.ProcessPoolExecutor(max_workers=3) as pool:
        groups=list(pool.map(chunk,[list(range(i,30,3)) for i in range(3)]))
    rows=sum(groups,[])
    (out/'results.json').write_text(json.dumps(rows))
    print(out,flush=True)
    rng=np.random.default_rng(276491)
    summary={}
    for layout in layouts:
        g=[r for r in rows if r['layout']==layout]
        totals=np.zeros((5,6))
        diffs=np.zeros((5,30,2))
        outcomes=np.zeros(4)
        source_ids=sorted({r['source'] for r in g})
        assert len(g)==300 and len(source_ids)==30
        for r in g:
            a,b=r['default'][0],r['specialist'][0]
            chosen=b if r['override'] else a
            random=a+(b-a)*r['random_switch']
            k=replicate.seeds.index(r['seed'])
            totals[k]+=[a,b,chosen,random,max(a,b),r['different']]
            diffs[k,source_ids.index(r['source'])]+=[chosen-a,chosen-random]
            outcomes+=[chosen>a,chosen<a,max(chosen-a,0),max(a-chosen,0)]
        boot=diffs[rng.integers(5,size=(20000,5,1)),rng.integers(30,size=(20000,1,30))].mean((1,2))
        summary[layout]=dict(columns=['default','balanced','targeted','random expected','best of two','queries'],mean=totals.mean(0).tolist(),per_seed=totals.tolist(),
                             mean_improved_harmed_scenes_and_tracks=(outcomes/5).tolist(),
                             intervals_per_eight_default_then_random=np.quantile(boot,[.025,.975],axis=0).tolist())
        print(layout,summary[layout]['mean'],flush=True)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))


if __name__=='__main__':
    run()
