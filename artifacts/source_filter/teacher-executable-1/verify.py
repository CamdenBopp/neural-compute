from pathlib import Path
import json
import wave
import numpy as np

out=Path(__file__).resolve().parent
fits=json.loads((out/"fits.json").read_text())
rows=[]
for mode,pitch in (("low",120),("mid",180),("high",240),("noise",0)):
    path=out/mode
    pcm=np.fromfile(path/"audio.f32","<f4").reshape(5,6080)
    with wave.open(str(path/"audio.wav"),"rb") as f:
        assert (f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getnframes())==(16000,1,2,30400)
        wav=np.frombuffer(f.readframes(30400),"<i2").reshape(5,6080)/32768
    for index,beta in enumerate(fits["taps"]):
        t=np.arange(5120)
        if pitch:
            excitation=((t+1)*pitch//16000-t*pitch//16000).astype(float)-pitch/16000
        else:
            state=7907+index
            draws=[]
            for _ in t:
                state=(1664525*state+1013904223)%2**32
                draws.append((state//256)/8388608-1)
            excitation=draws
        ref=np.zeros(5130)
        for i,v in enumerate(excitation):
            ref[i+10]=v+np.dot(beta,ref[i:i+10][::-1])
        actual=pcm[index,:5120].astype(float)
        ref=ref[10:]*.3/max(abs(ref))
        error=float(np.max(abs(ref-actual)))
        assert error<1e-6 and np.all(pcm[index,5120:]==0) and np.all(wav[index,5120:]==0)
        assert max(abs(wav[index,:5120]-actual))<2/32768
        estimated=None
        if pitch:
            y=actual[1024:-512]
            lags=np.arange(41,200)
            ac=np.array([np.dot(y[:-lag],y[lag:])/(np.linalg.norm(y[:-lag])*np.linalg.norm(y[lag:])) for lag in lags])
            peaks=np.flatnonzero((ac[1:-1]>=ac[:-2])&(ac[1:-1]>=ac[2:]))+1
            lag=lags[peaks[ac[peaks]>=.97*max(ac[peaks])][0]]
            estimated=16000/lag
        rows.append(dict(mode=mode,token=fits["rows"][index]["token"],max_pcm_error=error,estimated_pitch_hz=estimated,
                         pitch_error_hz=abs(estimated-pitch) if pitch else None))
(out/"verification.json").write_text(json.dumps(rows,indent=2)+"\n")
print("max sample error",max(x["max_pcm_error"] for x in rows),"pitch estimates",[(r["token"],r["estimated_pitch_hz"]) for r in rows if r["estimated_pitch_hz"]])
