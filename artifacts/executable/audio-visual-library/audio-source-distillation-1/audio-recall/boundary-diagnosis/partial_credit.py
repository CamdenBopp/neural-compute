"""Measure partial improvements directly on emitted audio segments."""
from pathlib import Path
import json
import numpy as np
from executable.verifiers import audio_segments,frequency_label

out=Path(__file__).resolve().parent
spec=json.loads((out.parent.parent/"valid/102012/spec.json").read_text())
def distance(expected,observed):
    last=list(range(len(observed)+1))
    for i,a in enumerate(expected,1):
        cur=[i]
        for j,b in enumerate(observed,1):
            cost=int(a[0]!=b[0] or abs(a[1]-b[1])>2.1)
            cur.append(min(last[j]+1,cur[-1]+1,last[j-1]+cost))
        last=cur
    return last[-1]
rows=[]
for actor in ("audio-7101","audio-7102"):
    for mark in (0,1):
        for drop in (0,1):
            checks=[]
            for i in range(13):
                p=out/actor/f"mark-{mark}-drop-{drop}"/str(i)
                verdict=json.loads((p/"verification.json").read_text())
                msg=verdict["expected"]
                previous=0
                expected=[]
                for c in msg:
                    word=spec["codebook"][c]
                    for k,bit in enumerate(word):
                        previous ^= int(bit)
                        expected.extend([(previous,spec["bit_ms"]),(2,spec["symbol_gap_ms"] if k==len(word)-1 else spec["bit_gap_ms"])])
                rate=spec["sample_rate"]
                segs=audio_segments(np.fromfile(p/"audio.f32","<f4"),rate)
                observed=[(frequency_label(data,rate,spec["frequencies_hz"]) if active else 2,b-a) for active,a,b,data in segs]
                loss=distance(expected,observed)
                assert (loss==0)==verdict["passed"]
                checks.append(dict(message=msg,expected_segments=len(expected),observed_segments=len(observed),edit_distance=loss))
            rows.append(dict(actor=actor,mark=mark,drop=drop,checks=checks,total_edits=sum(c["edit_distance"] for c in checks)))
(out/"partial-credit.json").write_text(json.dumps(rows,indent=2)+"\n")
print([(r["actor"],r["mark"],r["drop"],r["total_edits"]) for r in rows])
