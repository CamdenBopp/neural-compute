"""Test amplitude-aware nomination and exact random-shortlist controls."""
import itertools
import json
import tempfile
from pathlib import Path

import numpy as np

from . import fitted_track_verifier as study

v = study.verifier
ROOT = study.rep.prior.root


def run():
    prior = ROOT/'fitted-track-verifier-oipsjwwv'
    out = Path(tempfile.mkdtemp(prefix='refitted-shortlists-',dir=ROOT))
    protocol = dict(source=prior.name, primary='refit on original 192 bins before first-pass screening vs fixed screen; both use same refit_guard final verifier. Selected and ceiling 10 Hz matches. Archived cohort.',
                    control='Exact average over 1,820 four-edit subsets. Incumbent retained. Ties broken in ascending candidate index for random control.')
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2))
    rows = json.loads((prior/'results.json').read_text())
    files = json.loads((ROOT/'repair-category-shift-e3un_esn/manifest.json').read_text())
    _,coords,_ = study.audio.spectrogram(np.ones(study.audio.RATE))
    lookup = {tuple(c):i for i,c in enumerate(coords)}
    subsets = np.array([(0,*s) for s in itertools.combinations(range(1,17),4)])
    results = []
    for index,record in enumerate(files):
        group = [r for r in rows if r['source']==record['src_file']]
        if not group:
            continue
        noise = study.rep.rank.study.field.recorded(study.rep.data/record['filename'])
        for row in group:
            names = list(study.rep.prior.query.layouts)
            j = names.index(row['layout'])
            gaps = study.rep.prior.query.layouts[row['layout']]
            x,_,_,_,sound = study.rep.rank.study.study.recording(row['seed'],3*index+j,40,include_waveform=True,pair_gaps=gaps)
            _,_,mag = study.audio.spectrogram(sound+noise*np.sqrt((sound@sound)/(noise@noise)))
            y = np.rint(mag[[lookup[tuple(c)] for c in x]]*255)/255
            pool = v.study.trials(np.array(row['coords']))
            refitted = [v.refit(p,x[:192],y[:192]) for p in pool]
            loss = np.array([(v.fit.predict(x[192:],p,'rss')-y[192:])**2 for p in refitted])
            first,second = loss[:,:96].mean(1),loss[:,96:]
            ranking = np.argsort(first[1:],kind='stable')+1
            ids = np.vstack((row['ids'], np.r_[0,ranking[:4]], subsets))
            winners = ids[np.arange(len(ids)), np.argmin(second.mean(1)[ids],axis=1)]
            delta = second[0]-second
            accept = delta.mean(1)>delta.std(1,ddof=1)/np.sqrt(96)
            winners = np.where(accept[winners],winners,0)
            assert winners[0]==row['ids'][row['choices']['refit_guard']]
            hits = np.array(row['hits'])[:,0]
            metric = np.column_stack((hits[winners],hits[ids].max(1)))
            results.append(dict(source=row['source'],seed=row['seed'],layout=row['layout'],
                                fixed=metric[0].tolist(),refit=metric[1].tolist(),
                                random=metric[2:].mean(0).tolist()))
    assert len(results)==162
    totals = {k:np.sum([r[k] for r in results],axis=0).tolist() for k in ('fixed','refit','random')}
    (out/'results.json').write_text(json.dumps(results))
    (out/'totals.json').write_text(json.dumps(totals,indent=2))
    print(out,totals)


if __name__=='__main__':
    run()
