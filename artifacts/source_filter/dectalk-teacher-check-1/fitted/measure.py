import json
from pathlib import Path
import subprocess
import wave
import numpy as np

out=Path(__file__).resolve().parent
words=("see","she","fee","tea")
rates=(150,110,190)
def features(audio):
    frames=np.lib.stride_tricks.sliding_window_view(audio,320)[::80].astype(float)
    frames-=frames.mean(axis=1,keepdims=True)
    rms=np.sqrt(np.mean(frames**2,axis=1))
    active=np.flatnonzero(rms>rms.max()*10**(-42/20))
    assert rms.max()>1e-4 and len(active)>=12
    start,end=active[0],active[-1]+1
    frames=frames[start:end]
    power=abs(np.fft.rfft(frames*np.hanning(320),n=512))**2
    freq=np.fft.rfftfreq(512,1/16000)
    edges=np.geomspace(100,7800,17)
    bands=np.stack([power[:,(freq>=lo)&(freq<hi)].sum(axis=1) for lo,hi in zip(edges[:-1],edges[1:])],axis=1)
    periodic=[]
    for f in frames:
        scores=[np.dot(f[:-k],f[k:])/max(np.linalg.norm(f[:-k])*np.linalg.norm(f[k:]),1e-18) for k in range(40,229)]
        periodic.append(max(scores))
    chunks=np.array_split(np.arange(len(frames)),12)
    energy=np.stack([bands[k].mean(axis=0) for k in chunks])
    energy/=energy.max(axis=1,keepdims=True)
    db=10*np.log10(np.maximum(energy,1e-5))
    return dict(profile=db.tolist(),periodicity=[float(np.mean(np.array(periodic)[k])) for k in chunks],
                trim_start_sample=int(start*80),trim_end_sample=int((end-1)*80+320),samples=len(audio))
def run():
    records={}
    for rate in rates:
        for word in words:
            case=out/str(rate)/word
            case.mkdir(parents=True)
            teacher=case/"teacher.aiff"
            subprocess.run(["say","-v","Samantha","-r",str(rate),"-o",str(teacher),word],check=True,capture_output=True)
            raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(teacher),"-ar","16000","-ac","1","-f","f32le","-"])
            audio=np.frombuffer(raw,"<f4").astype(float)
            record=features(audio)
            (case/"features.json").write_text(json.dumps(record,indent=2)+"\n")
            records[rate,word]=record
    results=[]
    for rate in rates[1:]:
        for word in words:
            query=np.array(records[rate,word]["profile"])
            for scope in ("full","mean","onset","end"):
                def select(mat):
                    if scope=="mean":return mat.mean(axis=0)
                    if scope=="onset":return mat[:4]
                    if scope=="end":return mat[-4:]
                    return mat
                losses={w:float(np.mean((select(query)-select(np.array(records[150,w]["profile"])))**2)) for w in words}
                best=min(losses.values())
                ties=[w for w in words if abs(losses[w]-best)<1e-10]
                results.append(dict(rate=rate,word=word,scope=scope,distances=losses,best=ties,correct=ties==[word]))
    (out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
    print({s:sum(r["correct"] for r in results if r["scope"]==s) for s in ("full","mean","onset","end")})
if __name__=="__main__":
    run()
