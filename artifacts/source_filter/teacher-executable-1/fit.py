from pathlib import Path
import hashlib
import json
import subprocess
import numpy as np
from executable.compiler_sdk import compile_program_v2
from executable.runtime import execute

out=Path(__file__).resolve().parent
teacher=Path("artifacts/speech-teacher")
meta=json.loads((teacher/"corpus.json").read_text())
rows=[]
coeff=[]
for record in meta["records"]:
    token=record["token"]
    path=teacher/f"{token}.aiff"
    assert hashlib.sha256(path.read_bytes()).hexdigest()==record["source_sha256"]
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-ac","1","-ar","16000","-f","f32le","-"])
    signal=np.frombuffer(raw,"<f4").astype(float)
    period=record["estimated_period_samples"]
    start=max(0,min(record["window_start"]+512-4*period,len(signal)-8*period))
    train,test=np.split(signal[start:start+8*period],2)
    train=train-train.mean()
    windows=np.lib.stride_tricks.sliding_window_view(train,11)
    x=windows[:,:10][:,::-1]
    gram=x.T@x
    beta=np.linalg.solve(gram+np.eye(10)*1e-6*np.trace(gram)/10,x.T@windows[:,-1])
    roots=np.roots(np.r_[1,-beta])
    coeff.append(beta.tolist())
    freq=np.fft.rfftfreq(period,1/16000)
    bins=(freq>=100)&(freq<=4000)
    def shape(mag):
        db=20*np.log10(np.maximum(mag,mag.max()*.01))
        return db-db.mean()
    target=shape(abs(np.fft.rfft(test.reshape(4,period).mean(axis=0)))[bins])
    predicted=shape(1/abs(1-np.exp(-2j*np.pi*freq[bins,None]*np.arange(1,11)/16000)@beta))
    template=shape(abs(np.fft.rfft(train.reshape(4,period).mean(axis=0)))[bins])
    errors={k:float(np.mean((v-target)**2)**.5) for k,v in
            (("fitted",predicted),("flat",np.zeros_like(target)),("cycle",template))}
    rows.append(dict(token=token,period=period,train_start=start,teacher_sha256=record["source_sha256"],
                     heldout_log_envelope_rmse_db=errors,max_pole_radius=float(max(abs(roots)))))
(out/"fits.json").write_text(json.dumps(dict(rows=rows,taps=coeff),indent=2)+"\n")
assert all(row["max_pole_radius"]<1 for row in rows)
literal=",\n".join("{"+",".join(format(float(value),".17g") for value in taps)+"}" for taps in coeff)
src=(out/"render.c.in").read_text().replace("COEFFICIENTS",literal)
assert compile_program_v2(src,"c",out/"build")["ok"]
for mode in ["low","mid","high","noise"]:
    r=execute(out/"build/program.wasm",mode,out/mode,seed=7907)
    assert r["ok"],r
print([(r["token"],r["heldout_log_envelope_rmse_db"]) for r in rows])
