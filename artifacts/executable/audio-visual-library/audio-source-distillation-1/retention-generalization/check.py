import json
from pathlib import Path
import sys
import wave
import numpy as np
from executable import bootstrap,verifiers
from executable.runtime import execute
from executable.controller_transfer import sha

out=Path(__file__).resolve().parent
ret=out.parent/"retention"
def read(p):
    return json.loads(p.read_text())
def sine_test(case,f):
    with wave.open(str(case/"audio.wav"),"rb") as w:
        rate=w.getframerate()
        assert w.getsampwidth()==2 and w.getnchannels()==1
        y=np.frombuffer(w.readframes(w.getnframes()),"<i2").astype(float)/32768.
    result=dict(samples=len(y),rate=rate,passed=False)
    if rate!=8000 or len(y)!=1920:
        return result
    phase=2*np.pi*int(f)*np.arange(1600)/rate
    design=np.column_stack((np.cos(phase),np.sin(phase)))
    fit=np.linalg.lstsq(design,y[:1600],rcond=None)[0]
    rms=float(np.sqrt(np.mean((y[:1600]-design@fit)**2)))
    amp=float(np.linalg.norm(fit))
    quiet=bool(np.all(y[1600:]==0))
    return dict(result,amplitude=amp,unexplained_rms=rms,silent_gap=quiet,passed=quiet and abs(amp-.25)<=.01 and rms<.005)

cases={"echo":["a","a  b","line one\nline two\n","e\u0301","déjà vu","海の音","🚲 café","The quick brown fox. "*12],
       "oscillator":["317","440","503","653","997","1213","1601","2111"],
       "invented-text":["AAACCCDA","DC","ABCA","DCABDAC","AABBCCDD","ABACADBBCBDCCDDAA","D"*17,"DCBA"*8],
       "morse":["E","TA","CODE","MUSIC","SIGNAL","SOUND","MORSE","TIMING"]}
def run(actor):
    d=ret/("audio-7101" if actor=="base" else actor)
    prefix=d/("base" if actor=="base" else "adapted")
    jobs=[j for j in read(d/"plan.json")["jobs"] if j["family"] in cases]
    assert len(jobs)==12 and all((prefix/j["name"]/"metrics.json").exists() for j in jobs)
    target=out/actor
    target.mkdir(exist_ok=True)
    assert not (target/"results.json").exists()
    rows=[]
    for j in jobs:
        family=j["family"]
        trial=prefix/j["name"]
        spec=read(trial/"spec.json")
        manifest=read(trial/"evaluation_manifest.json")
        assert not set(cases[family]).intersection(manifest["development"]+manifest["sealed"])
        row=dict(name=j["name"],family=family,accepted=read(trial/"metrics.json")["success"],checks=[])
        rows.append(row)
        if not row["accepted"]:
            continue
        module=trial/"attempt-0/program.wasm"
        row["module_sha256"]=sha(module)
        scorer=bootstrap.verify if family in ("oscillator","echo") else verifiers.verify
        for i,msg in enumerate(cases[family]):
            case=target/j["name"]/str(i)
            if case.exists():
                recorded=read(case/"verification.json")
                assert recorded["message"]==msg
                execution=read(case/"result.json")
            else:
                execution=execute(module,msg,case,seed=spec["seed"])
            v=scorer(case,spec,msg,execution)
            rec=dict(message=msg,passed=v["passed"],error=v.get("error"))
            if family=="oscillator":
                rec["sine"]=sine_test(case,msg) if (case/"audio.wav").exists() else dict(passed=False)
            (case/"verification.json").write_text(json.dumps(rec,indent=2)+"\n")
            row["checks"].append(rec)
    (target/"results.json").write_text(json.dumps(rows,indent=2)+"\n")

if __name__=="__main__":
    run(sys.argv[1])
