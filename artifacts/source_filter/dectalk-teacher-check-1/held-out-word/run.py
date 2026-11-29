from pathlib import Path
import importlib.util
import json
import subprocess
import sys
import numpy as np
from executable.compiler_sdk import compile_program_v2
from executable.runtime import execute

out=Path(__file__).resolve().parent
teacher=out.parent
on=teacher.parent/"onset-controls-1"
spec=importlib.util.spec_from_file_location("measure",on/"measure.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
order=10
sets=(("see","she","fee","tea"),("sigh","shy","fie","tie"))
def path(word,rate):
    if rate!=150 and word in sets[0]:
        return teacher/str(rate)/(word+".wav")
    return teacher/"vowel-reference"/"DECtalk"/str(rate)/(word+".wav")
if len(sys.argv)>1:
    config=Path(sys.argv[1]).resolve()
    out=config.parent
    options=json.loads(config.read_text())
    sets=options["sets"]
    order=options.get("order",10)
    assert len(sets)==2 and all(len(words)==4 for words in sets)
    def path(word,rate):
        return out/options.get("recordings","teacher")/str(rate)/(word+".wav")
def samples(p):
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",p,"-ar","16000","-ac","1","-f","f32le","-"])
    return np.frombuffer(raw,"<f4").astype(float)
def fit(word):
    audio=samples(path(word,150))
    features=m.features(audio)
    audio=audio[features["trim_start_sample"]:features["trim_end_sample"]]
    bins=np.array_split(audio,12)
    coef=[]
    for part in [*bins,audio]:
        frames=np.lib.stride_tricks.sliding_window_view(part-part.mean(),order+1)
        x=frames[:,:order][:,::-1]
        gram=x.T@x
        beta=np.linalg.solve(gram+np.eye(order)*1e-5*np.trace(gram)/order,x.T@frames[:,-1])
        radius=np.max(abs(np.roots(np.r_[1.,-beta])))
        if radius>=1:
            beta*=np.power(.999/radius,np.arange(1,order+1))
        assert np.max(abs(np.roots(np.r_[1.,-beta])))<1
        coef.append(beta)
    mix=np.clip((np.asarray(features["periodicity"])-.4)/.5,0,1)
    return (np.array(coef),np.r_[mix,mix.mean()],np.array([np.sqrt(np.mean(p*p)) for p in bins]))
def literal(array):
    if np.ndim(array)==0:
        return format(array,".17g")
    return "{"+",".join(map(literal,array))+"}"
def key(word):
    return next((i,j) for i,words in enumerate(sets) for j,w in enumerate(words) if w==word)
template=(on/"executable/render.c.in").read_text().replace('"see","she","fee","tea"','"mix","src","end","nil"')
for token,replacement in (("[10]",f"[{order}]"),("k<10",f"k<{order}"),("k=9",f"k={order-1}")):
    assert token in template
    template=template.replace(token,replacement)
refs={(w,rate):np.array(m.features(samples(path(w,rate)))["profile"]) for words in sets for w in words for rate in (110,190)}
rows=[]
for onset,target in zip(*sets):
    for donor in sets[1]:
        if donor==target:
            continue
        a,b=fit(onset),fit(donor)
        mixed=tuple(np.concatenate((x[:4],y[4:])) for x,y in zip(a,b))
        work=out/target/donor
        code=template
        for idx,token in enumerate(("COEFFICIENTS","MIXTURE","ENVELOPE")):
            code=code.replace(token,literal(np.stack([params[idx] for params in (mixed,a,b,b)])))
        assert compile_program_v2(code,"c",work/"build")["ok"]
        for control in ("mix","src","end"):
            case=work/control
            assert execute(work/"build/program.wasm",control+"11",case,seed=98171)["ok"]
            query=np.array(m.features(samples(case/"audio.wav"))["profile"])
            for rate in (110,190):
                distances={w:float(np.sqrt(np.mean((query-ref)**2))) for (w,r),ref in refs.items() if r==rate}
                winner=min(distances,key=distances.get)
                rows.append(dict(target=target,onset=onset,donor=donor,control=control,rate=rate,nearest=winner,
                                 correct=winner==target,consonant=key(winner)[1]==key(target)[1],
                                 vowel=key(winner)[0]==key(target)[0],distances=distances))
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
for arm in ("mix","src","end"):
    group=[r for r in rows if r["control"]==arm]
    print(arm,[(k,sum(r[k] for r in group)) for k in ("correct","consonant","vowel")],np.mean([r["distances"][r["target"]] for r in group]))
