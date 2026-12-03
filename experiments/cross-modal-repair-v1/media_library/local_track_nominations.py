"""Use component-local reconstruction evidence for repair nomination."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import refitted_shortlists as prior

study = prior.study
v = prior.v


def nominate(x, target, pool):
    error = np.array([(v.fit.predict(x,p,'rss')-target)**2 for p in pool])
    gain = error[0]-error[1:]
    width = study.audio.RATE / (study.audio.WINDOW * study.audio.BAND)
    time, freq = x.T
    centers = (1-time[:,None])*pool[0,:,0] + time[:,None]*pool[0,:,1]
    distance = abs(freq[:,None]-centers)
    local = []
    protected = []
    for k, edit in enumerate(pool[1:]):
        owner = k//4
        new_center = (1-time)*edit[owner,0]+time*edit[owner,1]
        near = np.minimum(distance[:,owner], abs(freq-new_center))
        support = np.exp(-.5*(near/width)**2)
        neighbor_distance = np.delete(distance,owner,axis=1).min(1)
        neighbor = np.exp(-.5*(neighbor_distance/width)**2)
        score = np.average(gain[k],weights=support)
        collateral = np.average(np.maximum(-gain[k],0),weights=neighbor)
        local.append(score)
        protected.append(score-collateral)
    values = dict(global_error=gain.mean(1),local=local,protected=protected)
    ids = {k:1+np.argsort(-np.asarray(s),kind='stable')[:4] for k,s in values.items()}
    ids['per_component'] = 1 + np.arange(4)*4 + np.argmax(gain.mean(1).reshape(4,4),axis=1)
    return ids


def run(parent='fitted-track-verifier-oipsjwwv', cohort='repair-category-shift-e3un_esn'):
    root = prior.ROOT
    out = Path(tempfile.mkdtemp(prefix='local-nominations-',dir=root))
    plan = dict(parent=parent,cohort=cohort,primary='protected vs global shortlist ceiling at 10 Hz, plus selected matches with identical guarded refit verifier',
                rules='Fixed incumbent amplitudes at nomination. Gaussian local weights use distance to nearer old/new center and width RATE/WINDOW (41.67 Hz). Protected subtracts mean adverse error change weighted around nearest unchanged center. Per-component control uses global ranking within each of four components.',
                design='Paired scenes across sources and seeds as recorded in parent. No labels used until evaluation. Incumbent plus four edits per arm. Independent final bin set may share waveform samples with first pass.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    rows = json.loads((root/plan['parent']/'results.json').read_text())
    files = json.loads((root/cohort/'manifest.json').read_text())
    _,coords,_ = study.audio.spectrogram(np.ones(study.audio.RATE))
    lookup = {tuple(c):i for i,c in enumerate(coords)}
    results = []
    for i,record in enumerate(files):
        if record['silent']:
            continue
        noise = study.rep.rank.study.field.recorded(study.rep.data/record['filename'])
        for row in (r for r in rows if r['source']==record['src_file']):
            layout = row['layout']
            j = list(study.rep.prior.query.layouts).index(layout)
            x,_,_,_,sound = study.rep.rank.study.study.recording(row['seed'],3*i+j,40,include_waveform=True,pair_gaps=study.rep.prior.query.layouts[layout])
            _,_,mag = study.audio.spectrogram(sound+noise*np.sqrt((sound@sound)/(noise@noise)))
            y = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
            pool = v.study.trials(v.refit(np.array(row['coords']),x[:192],y[:192]))
            nominations = nominate(x[192:288],y[192:288],pool)
            assert nominations['global_error'].tolist()==row['ids'][1:]
            refits = [v.refit(p,x[:192],y[:192]) for p in pool]
            errors = np.array([(v.fit.predict(x[288:],p,'rss')-y[288:])**2 for p in refits])
            hits = np.array(row['hits'])
            arms = {}
            for name, candidates in nominations.items():
                ids = np.r_[0,candidates]
                k = ids[np.argmin(errors[ids].mean(1))]
                gain = errors[0]-errors[k]
                winner = int(k if gain.mean()>gain.std(ddof=1)/np.sqrt(len(gain)) else 0)
                arms[name] = dict(ids=ids.tolist(),winner=winner,selected=hits[winner].tolist(),ceiling=hits[ids].max(0).tolist())
            assert arms['global_error']['winner']==row['ids'][row['choices']['refit_guard']]
            results.append(dict(source=row['source'],seed=row['seed'],layout=layout,arms=arms))
    assert len(results)==len(rows)==len({(r['source'],r['seed'],r['layout']) for r in results})
    totals = {arm:{metric:np.sum([r['arms'][arm][metric] for r in results],axis=0).tolist() for metric in ('selected','ceiling')} for arm in results[0]['arms']}
    (out/'results.json').write_text(json.dumps(results))
    (out/'summary.json').write_text(json.dumps(totals,indent=2))
    print(out,totals)
    return out


if __name__=='__main__':
    run()
