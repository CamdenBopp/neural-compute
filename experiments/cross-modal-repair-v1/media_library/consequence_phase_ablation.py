"""Check which phase features explain the result on the frozen splits."""
import argparse
import json

import numpy as np
from .consequence_gate import ROOT


def run(directory):
    data=json.loads((directory/'summary.json').read_text())
    rows=json.loads((ROOT/data['archive']/'results.json').read_text())
    train=[r for r in rows if r['cohort']=='environmental']
    def columns(r):
        return np.column_stack([r['features'],r['phase']])
    x=np.vstack([columns(r) for r in train])
    y=np.ravel([r['single_delta'] for r in train])
    active=np.ravel([r['actions']['visual'] for r in train])!=0
    x,y=x[active],y[active]
    report={}
    for label,indices in [('phase_only',list(range(6,12))),('one_phase_score',[11]),('combined',list(range(12)))]:
        a=x[:,indices]
        mean=a.mean(0);scale=np.maximum(a.std(0),1e-8)
        z=(a-mean)/scale
        w=np.linalg.solve(z.T@z+.03*len(a)*np.eye(len(indices)),z.T@(y-y.mean()))
        out={}
        for cohort in ('shifted','third'):
            differences={}
            count=0
            baseline=0
            for r in rows:
                if r['cohort']!=cohort:continue
                act=np.asarray(r['actions']['visual'])!=0
                allow=((columns(r)[:,indices]-mean)/scale)@w+y.mean()>0
                idx=int((act&allow)@np.array([8,4,2,1]))
                score=r['subset10'][idx]
                count+=score
                baseline+=r['subset10'][0]
                differences[r['source']]=differences.get(r['source'],0)+score-r['subset10'][0]
            if label=='combined':assert count==data['totals'][cohort]['with_phase'][0]
            out[cohort]=dict(matches=count,gain=count-baseline,source_differences=differences)
        report[label]=out
    (directory/'ablation.json').write_text(json.dumps(report,indent=2))
    for label,table in report.items():
        for cohort,r in table.items():
            d=np.array(list(r['source_differences'].values()))
            print(label,cohort,r['matches'],int(sum(d>0)),int(sum(d==0)),int(sum(d<0)))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory')
    run(ROOT/parser.parse_args().directory)
