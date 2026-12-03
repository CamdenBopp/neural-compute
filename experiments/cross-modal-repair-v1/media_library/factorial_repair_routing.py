"""Cross a track's shape with the edit it needs; transfer image supervision to audio."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np
from . import visual_bend_transfer as study

ROOT = study.base.prior.ROOT
audio = study.audio
TIMES = np.linspace(.04,.96,32)
OFFSETS = np.linspace(-70,70,29)
LABELS = ('keep','shift_up','shift_down','bend_up','bend_down')


def edits(t, profile):
    curve = np.interp(t,study.GRID,profile)
    return np.stack((np.zeros_like(t),np.full_like(t,16),np.full_like(t,-16),48*curve,-48*curve))


def evidence(pixels):
    # Subtract local background, then estimate the displacement of observed energy.
    mass = np.maximum(pixels-np.quantile(pixels,.2,axis=1,keepdims=True),0)**2
    return mass@OFFSETS/(mass.sum(1)+1e-10)


def fit_classifier(x,y):
    z = np.column_stack((x/16,(x/16)**2))
    mean=z.mean(0)
    scale=np.maximum(z.std(0),1e-6)
    z=(z-mean)/scale
    target=np.eye(5)[y]
    w=np.linalg.solve(z.T@z+.05*len(x)*np.eye(z.shape[1]),z.T@(target-target.mean(0)))
    return mean,scale,w,target.mean(0)


def classify(obs,model):
    mean,scale,w,bias=model
    z=np.r_[obs/16,(obs/16)**2]
    return int(np.argmax(((z-mean)/scale)@w+bias))


def visual_training(profile):
    rng=np.random.default_rng(3720)
    E=edits(TIMES,profile)
    x,y=[],[]
    for _ in range(200):
        slope=rng.uniform(-120,120)
        line=rng.uniform(700,1200)+slope*TIMES
        distractor=line+rng.uniform(-100,100)+rng.uniform(-80,80)*(TIMES-.5)
        width=rng.uniform(12,30)
        for curved in (False,True):
            path=line+curved*rng.choice([-32.,32.])*4*TIMES*(1-TIMES)
            for label in range(5):
                cols=path[:,None]-E[label,:,None]+OFFSETS
                target=np.exp(-.5*((cols-path[:,None])/width)**2)
                clutter=.6*np.exp(-.5*((cols-distractor[:,None])/width)**2)
                pixels=np.clip(np.maximum(target,clutter)+rng.normal(0,.07,target.shape),0,1)
                x.append(evidence(np.rint(255*pixels)/255)); y.append(label)
    x,y=np.array(x),np.array(y)
    shuffled=np.concatenate([rng.permutation(v) for v in y.reshape(-1,5)])
    return fit_classifier(x,y),fit_classifier(x,shuffled)


def run(replication=False, cohort=None, seeds=None):
    out=Path(tempfile.mkdtemp(prefix='factorial-routing-',dir=ROOT))
    plan=dict(primary='Five-way visual classifier accuracy vs shuffled visual labels and fixed closest-template rule in paired linear and curved acoustic scenes. Secondary: final 10 Hz trajectory matches and clean regressions.',
              construction='Known target track supplied; each scene crossed with five signed corrections (including keep) in two geometries. True track minus the requested correction is the incumbent. All five actions share the same sparse local samples. Correct inverse guaranteed. No refinement or second verifier.',
              signals='18 existing 0 dB field backgrounds, two fresh mixture seeds, three layouts, 32 time columns x 29 spectral samples. Quantized bilinear spectrogram readout. Macro-average equally across states; this availability and prevalence are designed.',
              training='2000 procedural grayscale strip examples; 5-way ridge classifier on displacement centroids and their squares. No audio training. Native template baseline minimizes squared difference between observed centroids and template. RMS size of shift 16 Hz; bend about 14 Hz.')
    cohort=cohort or ('repair-category-shift-e3un_esn' if replication else 'nomination-holdout-eeq6qh14')
    seeds=seeds or ((23519,23520) if replication else (52401,52402))
    plan.update(cohort=cohort,seeds=seeds,signals='0 dB field backgrounds from specified manifest; omit exact-silent center clips. Quantized bilinear spectrogram readout, balanced actions.')
    if replication:
        plan.update(signals='27 non-silent field recordings in four different categories, two new mixture seeds, unchanged signal and measurement settings.',followup='Keep incumbent if visual and template disagree; compare correct repairs and clean regressions to both individual rules.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    profile=study.lessons()[1]['visual']
    visual,shuffled=visual_training(profile)
    np.savez(out/'weights.npz',**{k+str(i):v for k,m in [('visual',visual),('shuffled',shuffled)] for i,v in enumerate(m)})
    files=json.loads((ROOT/cohort/'manifest.json').read_text())
    rep=study.base.study.rep
    sample_times=np.arange(audio.RATE)/audio.RATE
    E=edits(TIMES,profile)
    dense=edits(np.linspace(0,1,101),profile)
    costs=abs(dense[:,None]-dense).mean(2)
    assert np.all(costs[np.triu_indices(5,1)]>10)
    result=[]
    for i,record in enumerate(files):
        if record['silent']:
            continue
        noise=rep.rank.study.field.recorded(rep.data/record['filename'])
        for seed in seeds:
            for j,(layout,gaps) in enumerate(rep.prior.query.layouts.items()):
                scene=3*i+j
                _,_,start,end=rep.rank.study.study.recording(seed,scene,40,pair_gaps=gaps)
                rng=np.random.default_rng([seed,scene,145])
                owner=int(rng.integers(4))
                angle=rng.uniform(0,2*np.pi,(4,1))
                gain=rng.uniform(.5,1,(4,1))
                bends=rng.permutation([-32.,-32.,32.,32.])
                for kind in ('linear','curved'):
                    _,cycles,_=study.base.signal_state(sample_times,start,end,bends,np.zeros(4),kind)
                    sound=(gain*np.sin(2*np.pi*cycles+angle)).sum(0)
                    mix=sound+noise*np.sqrt((sound@sound)/(noise@noise))
                    _,coords,mag=audio.spectrogram(mix)
                    ts=np.unique(coords[:,0]); fs=audio.LOW+audio.BAND*np.unique(coords[:,1])
                    spec=mag.reshape(len(ts),len(fs))
                    high=np.searchsorted(ts,TIMES)
                    weight=(TIMES-ts[high-1])/(ts[high]-ts[high-1])
                    slices=spec[high-1]*(1-weight[:,None])+spec[high]*weight[:,None]
                    truth=study.base.signal_state(TIMES,start,end,bends,np.zeros(4),kind)[0][owner]
                    for label in range(5):
                        centers=truth-E[label]
                        strip=np.array([np.interp(c+OFFSETS,fs,row) for c,row in zip(centers,slices,strict=True)])
                        obs=evidence(np.rint(255*strip)/255)
                        choices=dict(visual=classify(obs,visual),shuffled=classify(obs,shuffled),
                                     template=int(np.argmin(((E-obs)**2).mean(1))),keep=0)
                        if replication:
                            choices['agreement'] = choices['visual'] if choices['visual']==choices['template'] else 0
                        result.append(dict(source=record['src_file'],seed=seed,layout=layout,kind=kind,
                                           owner=owner,label=label,choices=choices,features=obs.tolist()))
    assert len(result)==60*sum(not r['silent'] for r in files)
    (out/'results.json').write_text(json.dumps(result))
    summary={}
    for k in result[0]['choices']:
        table=np.zeros((5,5),int)
        for r in result:table[r['label'],r['choices'][k]]+=1
        summary[k]=dict(confusion=table.tolist(),correct=int(table.trace()),per_kind={kind:sum(r['choices'][k]==r['label'] for r in result if r['kind']==kind) for kind in ('linear','curved')})
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out,summary)
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--replication',action='store_true')
    run(parser.parse_args().replication)
