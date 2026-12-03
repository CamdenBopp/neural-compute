"""Audit recurrence specificity, search budgets, rendered files and weight-only recall."""
import argparse
import itertools
import json
import wave
from pathlib import Path

import numpy as np
from PIL import Image
from . import invent_routines as study


def run(directory):
    records=json.loads((directory/'results.json').read_text())
    image,pcm=study.media_inputs()
    caps=(250,1100,5000,12000)
    audit=[]
    for row in records:
        seed=row['seed']
        rng=np.random.default_rng([seed,89421])
        base=study.model()
        base.load_weights(str(directory/f'base-{seed}.safetensors'))
        distilled=study.model()
        distilled.load_weights(str(directory/f'distilled-{seed}.safetensors'))
        library=tuple(map(tuple,row['library']))
        verified=[tuple(r['program']) for r in row['lessons'] if r['success']]
        assert study.mine(verified)==(library,row['compression'])
        forbidden={study.execute(p,study.EVAL).tobytes() for p in row['generic_programs']+row['unrelated_programs']}
        acquisition=[r['task'] for r in row['lessons']]
        familiar=[r['task'] for r in row['tests']]
        lessons={study.execute(p,study.EVAL).tobytes() for p in acquisition}
        tests={study.execute(p,study.EVAL).tobytes() for p in familiar}
        assert len(tests)==24 and not tests.intersection(lessons|forbidden)
        excluded=forbidden|lessons|tests
        # Match expanded length, exclude common motif and cheap <=3-op semantics.
        for n in (0,1,2,3):
            excluded.update(study.execute(p,study.EVAL).tobytes() for p in itertools.product(range(study.PAD),repeat=n))
        new=[]
        while len(new)<len(familiar):
            p=tuple(map(int,rng.integers(study.PAD,size=5)))
            if any(w in [p[i:i+len(w)] for i in range(len(p)-len(w)+1)] for w in library):
                continue
            sig=study.execute(p,study.EVAL).tobytes()
            if sig not in excluded:
                new.append(p);excluded.add(sig)
        per={}
        for name,group in [('recurring',familiar),('unrelated',new)]:
            rows=[]
            for p in group:
                seen=study.execute(p,pcm[:32])
                prob=study.probabilities(base,seen)
                arms={}
                for arm,lib in [('none',()),('mined',library)]:
                    q,calls,n,f=study.search(seen,prob,lib,caps[-1],int(caps[-1]*13/11))
                    ok=q is not None and np.array_equal(study.execute(q,study.EVAL),study.execute(p,study.EVAL))
                    arms[arm]=dict(count=n,fuel=f,solved=[bool(ok and n<=cap and f<=int(cap*13/11)) for cap in caps],calls=calls)
                rows.append(dict(task=p,arms=arms))
            per[name]=rows
        def recalled(net,group):
            return sum(np.array_equal(study.execute(study.greedy(study.probabilities(net,study.execute(p,study.PROBES))),study.EVAL),study.execute(p,study.EVAL)) for p in group)
        seen_solutions=[r for r in row['tests'] if r['arms']['mined']['success'] and any(len(call)>1 for call in r['arms']['mined']['calls'])]
        with wave.open(str(directory/f'audio-reuse-{seed}.wav'),'rb') as wav:
            actual=np.frombuffer(wav.readframes(wav.getnframes()),dtype=np.uint8)
        assert np.array_equal(actual,study.execute(seen_solutions[0]['task'],pcm))
        assert np.array_equal(np.asarray(Image.open(directory/f'image-lesson-{seed}.png')),study.execute(verified[0],image))
        assert all(sum(t['arms'][arm]['solved'][1] for t in per['recurring'])==sum(t['arms'][arm]['success'] for t in row['tests']) for arm in ('mined','none'))
        audit.append(dict(seed=seed,curves=per,distilled_lesson_recall=recalled(distilled,acquisition),
                          distilled_test_recall=recalled(distilled,familiar)))
    summary={name:{arm:[sum(t['arms'][arm]['solved'][i] for r in audit for t in r['curves'][name]) for i in range(len(caps))] for arm in ('none','mined')} for name in ('recurring','unrelated')}
    summary.update(caps=caps,distilled_seen=sum(r['distilled_lesson_recall'] for r in audit),
                   distilled_unseen=sum(r['distilled_test_recall'] for r in audit))
    (directory/'specificity-audit.json').write_text(json.dumps(audit))
    (directory/'specificity-summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    run(parser.parse_args().directory)
