"""Bootstrap paired per-source route differences, preserving repeated scenes."""
import argparse
import json
from collections import Counter
import numpy as np
from .one_check_family_shift import ROOT


def run(out):
    rows=json.loads((out/'results.json').read_text())
    report={}
    for c in sorted({r['cohort'] for r in rows}):
        report[c]={}
        for kind in ('linear','curved','interrupted'):
            group=[r for r in rows if r['cohort']==c and r['kind']==kind]
            diffs={}
            for comparator in ('uniform','template'):
                source=Counter()
                for r in group:
                    source[r['source']]+=r['selected']['trained'][0]-r['selected'][comparator][0]
                d=np.array(list(source.values()))
                boot=np.random.default_rng(87122).choice(d,(20000,len(d))).mean(1)
                diffs[comparator]=dict(gain=float(d.sum()),wins=int(sum(d>0)),ties=int(sum(d==0)),losses=int(sum(d<0)),
                                       interval_per_source=np.quantile(boot,[.025,.975]).tolist())
            report[c][kind]=diffs
    (out/'source-audit.json').write_text(json.dumps(report,indent=2))
    print(report)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory')
    run(ROOT/parser.parse_args().directory)
