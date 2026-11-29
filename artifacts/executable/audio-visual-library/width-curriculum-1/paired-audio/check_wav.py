"""Decode archived integer PCM by millisecond activity and positive zero crossings."""
from pathlib import Path
import json
import sys
import wave
import numpy as np
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def decode(path,s):
    with wave.open(str(path)) as f:
        assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(8000,1,2)
        pcm=np.frombuffer(f.readframes(f.getnframes()),"<i2").astype(float)
    if not len(pcm) or len(pcm)%8:return None
    active=np.max(abs(pcm.reshape(-1,8)),axis=1)>128
    edges=np.r_[0,np.flatnonzero(active[1:]!=active[:-1])+1,len(active)]
    if not active[0] or active[-1]:return None
    words={v:k for k,v in s["codebook"].items()}
    bits=""
    prev=0
    msg=""
    for i in range(0,len(edges)-1,2):
        a,b,c=edges[i:i+3]
        if b-a!=s["bit_ms"]:return None
        tone=pcm[8*a:8*b]
        crossings=np.count_nonzero((tone[:-1]<=0)&(tone[1:]>0))
        freq=crossings*1000/(b-a)
        distances=np.abs(np.array(s["frequencies_hz"])-freq)
        bit=int(np.argmin(distances))
        if distances[bit]>1000/(b-a)+1:return None
        bits+=str(bit^prev)
        prev=bit
        if c-b==s["symbol_gap_ms"]:
            if bits not in words:return None
            msg+=words[bits]
            bits=""
        elif c-b!=s["bit_gap_ms"]:return None
    return msg if not bits else None

actor=sys.argv[1]
rows=[]
for j in read(out/"plan.json")["jobs"]:
    s=j["spec"]
    for i,msg in enumerate(j["dev"]+j["sealed"]):
        ref=out.parent/"paired-device-check"/str(s["seed"])/"audio"/str(i)/"audio.wav"
        assert decode(ref,s)==msg
        case=out/actor/str(s["seed"])/"attempt-0"/(f"development-{i}" if i<2 else f"sealed-{i-2}")
        if (case/"audio.wav").exists():
            decoded=decode(case/"audio.wav",s)
            rows.append(dict(seed=s["seed"],message=msg,decoded=decoded,strict=read(case/"verification.json")["passed"]))
(out/f"{actor}-wav-check.json").write_text(json.dumps(rows,indent=2)+"\n")
print(len(rows),sum(r['decoded']==r['message'] for r in rows),sum(r['strict']!=(r['decoded']==r['message']) for r in rows))
