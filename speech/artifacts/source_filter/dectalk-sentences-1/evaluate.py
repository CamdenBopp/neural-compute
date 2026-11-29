import json
from pathlib import Path
import torch,whisper
from scipy.io.wavfile import read
from corpus import tokens,out

def errors(ref,hyp):
    prev=list(range(len(hyp)+1))
    for i,a in enumerate(ref,1):
        nxt=[i]
        for j,b in enumerate(hyp,1):
            nxt.append(min(nxt[-1]+1,prev[j]+1,prev[j-1]+(a!=b)))
        prev=nxt
    return prev[-1]

def main():
    torch.set_num_threads(2);torch.set_num_interop_threads(1)
    m=whisper.load_model(str(Path.home()/".cache/whisper/base.en.pt"),device="cpu")
    rows=json.loads((out/"manifest.json").read_text())
    assert len(set(r["text"].lower() for r in rows))==len(rows)
    result=[]
    for i,r in enumerate(rows):
        if r["split"]!="test":continue
        for arm in ("teacher","word-baseline","sentence-trained"):
            t=m.transcribe(str(out/arm/f"{i:03}.wav"),language="en",fp16=False,temperature=0,
                           condition_on_previous_text=False,verbose=None)["text"].strip()
            result.append(dict(index=i,arm=arm,transcript=t,errors=errors(tokens(r["text"]),tokens(t)),words=len(tokens(r["text"]))))
        (out/"recognition.json").write_text(json.dumps(result,indent=2))
    for arm in ("teacher","word-baseline","sentence-trained"):
        g=[a for a in result if a["arm"]==arm]
        print(arm,sum(r["errors"] for r in g),sum(r["words"] for r in g))
if __name__=="__main__":main()
