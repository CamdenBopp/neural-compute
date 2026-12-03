"""Count beneficial and harmful additional bends enabled by removing the guard."""
import argparse
import json
from collections import Counter

import numpy as np
from .bend_threshold_audit import ROOT


def run(out):
    report={}
    for split in ('replay','fresh'):
        archive=(out/(split+'-archive.txt')).read_text().strip()
        rows=json.loads((ROOT/archive/'results.json').read_text())
        report[split]={}
        for kind in ('linear','curved','interrupted'):
            source=Counter()
            changed=Counter()
            group=[r for r in rows if r['kind']==kind]
            for r in group:
                gates=r['decisions']
                assert not gates['guard'] or gates['mean']
                added=int(gates['mean'])-int(gates['guard'])
                source[r['source']]+=added*r['raw'][0]
                if added:
                    changed[str(r['raw'][0])]+=1
            d=np.array(list(source.values()))
            ci=np.quantile(np.random.default_rng(12259).choice(d,(20000,len(d))).mean(1),[.025,.975])
            report[split][kind]=dict(additional_edits=changed,delta=int(d.sum()),wins=int(sum(d>0)),ties=int(sum(d==0)),
                                     losses=int(sum(d<0)),interval_per_source=ci.tolist())
    (out/'disagreement.json').write_text(json.dumps(report,indent=2))
    print(report)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory')
    run(ROOT/parser.parse_args().directory)
