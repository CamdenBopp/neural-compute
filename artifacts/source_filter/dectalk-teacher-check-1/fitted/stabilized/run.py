import importlib.util
import json
from pathlib import Path
import subprocess
import wave
import numpy as np
from executable.compiler_sdk import compile_program_v2
from executable.runtime import execute

out=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("teacher_features",out.parent/"measure.py")
feature=importlib.util.module_from_spec(spec)
spec.loader.exec_module(feature)
def read(p):
    return json.loads(p.read_text())
def literal(a):
    return "{"+",".join(literal(x) if np.ndim(x)>0 else format(x,".17g") for x in a)+"}"
coefs=[];gains=[];mixes=[]
for word in feature.words:
    case=out.parent/"150"/word
    recorded=read(case/"features.json")
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(case/"teacher.aiff"),"-ar","16000","-ac","1","-f","f32le","-"])
    audio=np.frombuffer(raw,"<f4").astype(float)[recorded["trim_start_sample"]:recorded["trim_end_sample"]]
    parts=np.array_split(audio,12)
    local=[]
    for part in [*parts,audio]:
        windows=np.lib.stride_tricks.sliding_window_view(part-part.mean(),11)
        x=windows[:,:10][:,::-1]
        gram=x.T@x
        beta=np.linalg.solve(gram+np.eye(10)*1e-5*np.trace(gram)/10,x.T@windows[:,-1])
        radius=float(np.max(abs(np.roots(np.r_[1.,-beta]))))
        if radius>=1:
            # Scaling lag k by factor**k scales every pole by factor.
            beta=beta*(0.999/radius)**np.arange(1,len(beta)+1)
        local.append(beta)
    coefs.append(local)
    gains.append([float(np.sqrt(np.mean(p*p))) for p in parts])
    mix=np.clip((np.array(recorded["periodicity"])-.4)/.5,0,1)
    mixes.append([*mix,mix.mean()])
radii=[[float(np.max(abs(np.roots(np.r_[1.,-b])))) for b in local] for local in coefs]
(out/"pole-radii.json").write_text(json.dumps(radii)+"\n")
assert np.max(radii)<1
src=(out/"render.c.in").read_text().replace("COEFFICIENTS",literal(coefs)).replace("MIXTURE",literal(mixes)).replace("ENVELOPE",literal(gains))
assert compile_program_v2(src,"c",out/"build")["ok"]
rows=[]
for word in feature.words:
    for control in ("00","01","10","11"):
        case=out/word/control
        r=execute(out/"build/program.wasm",word+control,case,seed=98171)
        assert r["ok"],r
        with wave.open(str(case/"audio.wav"),"rb") as f:
            assert (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())==(1,2,16000,6000)
            wav=np.frombuffer(f.readframes(6000),"<i2")/32768.
        pcm=np.fromfile(case/"audio.f32","<f4")
        assert np.max(abs(wav-pcm))<2/32768 and abs(np.max(abs(pcm))-.35)<1e-5
        sample=feature.features(wav)
        (case/"features.json").write_text(json.dumps(sample)+"\n")
        for rate in (110,190):
            distances={w:float(np.mean((np.array(sample["profile"])-read(out.parent/str(rate)/w/"features.json")["profile"])**2)) for w in feature.words}
            best=min(distances,key=distances.get)
            rows.append(dict(word=word,control=control,teacher_rate=rate,nearest=best,own_rmse=distances[word]**.5,distances=distances))
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
print([(c,sum(r["word"]==r["nearest"] for r in rows if r["control"]==c),np.mean([r["own_rmse"] for r in rows if r["control"]==c])) for c in ("00","01","10","11")])
