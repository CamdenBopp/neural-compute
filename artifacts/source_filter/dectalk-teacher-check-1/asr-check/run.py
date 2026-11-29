import json
import re
import subprocess
import wave
from pathlib import Path
import numpy as np
import torch
import whisper

out=Path(__file__).resolve().parent
parent=out.parent
checkpoint=Path.home()/".cache/whisper/base.en.pt"
assert checkpoint.is_file()
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
model=whisper.load_model(str(checkpoint),device="cpu")
aliases={}
for alternatives in ("sigh sai","shy shai","fie fye","tie ty","bay bae","day dey","pay pei","kay k","see sea",
                     "she","fee","tea tee t","bee be b","dee d","pea pee p","key"):
    words=alternatives.split()
    aliases.update({w:words[0] for w in words})
def normalize(text):
    return [aliases.get(w,w) for w in re.findall("[a-z]+",text.lower())]
def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1):
            nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]
def pcm(p):
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",p,"-ar","16000","-ac","1","-f","s16le","-"])
    return np.frombuffer(raw,"<i2")
rows=[]
for name,folder,targets,orig,teacher in [
    ("fricatives",parent/"held-out-word",["sigh","shy","fie","tie"],["see","she","fee","tea"],parent/"vowel-reference/DECtalk/150"),
    ("stops10",parent/"held-out-stops",["bay","day","pay","kay"],["bee","dee","pea","key"],parent/"held-out-stops/teacher/150"),
    ("stops18",parent/"stop-order-18",["bay","day","pay","kay"],["bee","dee","pea","key"],parent/"held-out-stops/teacher/150")]:
    for offset in (1,2,3):
        sequence=[(k+offset)%4 for k in (0,2,1,3)]
        for arm in ("teacher","mix","src","end"):
            paths=[];target_words=[];own=[]
            for idx in sequence:
                word=targets[idx]
                donor=targets[(idx+offset)%4]
                paths.append(teacher/(word+".wav") if arm=="teacher" else folder/word/donor/arm/"audio.wav")
                target_words.append(word)
                own.append(orig[idx] if arm=="src" else donor if arm=="end" else word)
            case=out/name/str(offset)/arm
            case.mkdir(parents=True,exist_ok=True)
            signal=np.concatenate([np.concatenate((pcm(p),np.zeros(4000,dtype="<i2"))) for p in paths])
            with wave.open(str(case/"input.wav"),"wb") as f:
                f.setparams((1,2,16000,0,"NONE","not compressed"))
                f.writeframes(signal.tobytes())
            result=model.transcribe(signal.astype(np.float32)/32768,language="en",fp16=False,temperature=0,
                                    condition_on_previous_text=False,verbose=None)
            hypothesis=normalize(result["text"])
            row=dict(group=name,offset=offset,arm=arm,target=target_words,own=own,text=result["text"],
                     tokens=hypothesis,errors=distance(target_words,hypothesis),own_errors=distance(own,hypothesis))
            rows.append(row)
            (case/"transcript.json").write_text(json.dumps(row,indent=2)+"\n")
    print(name,[(a,sum(r["errors"] for r in rows if r["group"]==name and r["arm"]==a)) for a in ("teacher","mix","src","end")],flush=True)
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
