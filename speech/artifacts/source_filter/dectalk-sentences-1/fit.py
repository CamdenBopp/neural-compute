import json, sys, hashlib
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from scipy.spatial.distance import cdist
from scipy.io.wavfile import read
from numba import njit
torch.set_num_threads(3)
from corpus import out, tokens
base=out.parent/"dectalk-250-1"
sys.path.insert(0,str(base))
from train import WordVoice,words,rate,fft,hop,window,frames,waveform,save_audio

def spec(path):
    sr,a=read(path)
    assert sr==rate
    x=torch.tensor(a.astype(np.float32)/32768)
    active=torch.where(x.abs()>x.abs().max()*.002)[0]
    x=x[max(0,int(active[0])-hop):int(active[-1])+hop+1]
    return torch.log1p(8*torch.stft(x,fft,hop,window=window,return_complex=True).abs())

def align_features(s):
    pooled=F.avg_pool1d(s[:128].T.unsqueeze(1),4).squeeze(1)
    return pooled[::2].numpy()

@njit
def boundaries(cost,owners):
    m,n=cost.shape
    dp=np.full((m+1,n+1),1e10);dp[0,0]=0.
    move=np.zeros((m,n),np.int8)
    for i in range(m):
        for j in range(n):
            v=dp[i,j];k=0
            if dp[i,j+1]+.1<v:v=dp[i,j+1]+.1;k=1
            if dp[i+1,j]+.1<v:v=dp[i+1,j]+.1;k=2
            dp[i+1,j+1]=cost[i,j]+v;move[i,j]=k
    i=m-1;j=n-1
    ends=np.zeros(owners[-1]+1,np.int64)
    while i>=0 and j>=0:
        ends[owners[i]]=max(ends[owners[i]],j+1)
        k=move[i,j]
        if k!=2:i-=1
        if k!=1:j-=1
    return ends

class SentenceVoice(nn.Module):
    def __init__(self):
        super().__init__()
        self.voice=WordVoice()
        self.voice.load_state_dict(torch.load(base/"voice.pt",weights_only=True)["state"])
        self.context=nn.Sequential(nn.Linear(96*3+3,96),nn.Tanh(),nn.Linear(96,96))
        nn.init.zeros_(self.context[-1].weight);nn.init.zeros_(self.context[-1].bias)
    def forward(self,idx,flags):
        em=self.voice.embedding(idx)
        context=torch.cat([em.flatten(1),flags],1)
        e=em[:,1]+self.context(context)
        time=F.interpolate(self.voice.timeline(e).reshape(-1,48,24),frames,mode="linear",align_corners=True)
        return self.voice.acoustics(time),self.voice.duration(e).flatten()

def inputs(text):
    w=tokens(text);ids=[words.index(t) for t in w]
    import re
    breaks={len(tokens(text[:m.start()]))-1 for m in re.finditer('[,;]',text)}
    return (torch.tensor([[ids[max(i-1,0)],x,ids[min(i+1,len(w)-1)]] for i,x in enumerate(ids)]),
            torch.tensor([[i==0,i==len(w)-1,i in breaks] for i in range(len(w))],dtype=torch.float))

def main():
    rows=json.loads((out/"manifest.json").read_text())
    unique={w for r in rows for w in tokens(r['text'])}
    refs={w:align_features(spec(base/"train"/(w+".wav"))) for w in unique}
    data=[]
    for i,r in enumerate(rows):
        s=spec(out/"teacher"/f"{i:03}.wav")
        ref=[refs[w] for w in tokens(r["text"])]
        costs=cdist(np.concatenate(ref),align_features(s),metric="euclidean")
        owners=np.repeat(np.arange(len(ref)),list(map(len,ref)))
        ends=boundaries(costs,owners)*2;ends[-1]=s.shape[1]
        assert (np.diff(np.r_[0,ends])>0).all(),(i,ends)
        chunks=s.tensor_split(ends[:-1].tolist(),dim=1)
        data.append((*inputs(r["text"]),torch.stack([F.interpolate(c[None],frames,mode="linear",align_corners=True)[0] for c in chunks]),
                     torch.tensor([c.shape[1]*hop/rate for c in chunks])))
    train=[d for d,r in zip(data,rows) if r["split"]=="train"]
    ids,flags,target,duration=map(torch.cat,zip(*train))
    print("aligned",len(train),"training sentences",flush=True)
    model=SentenceVoice()
    original=WordVoice().eval()
    original.load_state_dict(torch.load(base/"voice.pt",weights_only=True)["state"])
    opt=torch.optim.AdamW(model.parameters(),lr=.0005)
    for step in range(650):
        ix=torch.randint(len(ids),(32,))
        p,d=model(ids[ix],flags[ix])
        loss=F.mse_loss(p,target[ix])+F.mse_loss(d,duration[ix])
        opt.zero_grad();loss.backward();opt.step()
        if (step+1)%200==0:print(step+1,float(loss.detach()),flush=True)
    torch.save(dict(state=model.state_dict(),parent_sha256=hashlib.sha256((base/"voice.pt").read_bytes()).hexdigest(),steps=650),out/"sentence-voice.pt")
    model.load_state_dict(torch.load(out/"sentence-voice.pt",weights_only=True)["state"])
    scores=[]
    with torch.no_grad():
        for i,(row,(ids,flags,tgt,dur)) in enumerate(zip(rows,data)):
            if row["split"]!="test":continue
            for name,(p,d) in [("word-baseline",original(ids[:,1])),("sentence-trained",model(ids,flags))]:
                folder=out/name;folder.mkdir(exist_ok=True)
                if name=="word-baseline":
                    pcm=np.concatenate([part for a,b in zip(p,d) for part in (waveform(a,b),np.zeros(hop*4))])
                else:
                    spans=[F.interpolate(a[None],max(3,round(float(b)*rate/hop)),mode="linear",align_corners=True)[0] for a,b in zip(p,d)]
                    full=torch.cat(spans,1)
                    pcm=waveform(full,(full.shape[1]-1)*hop/rate)
                save_audio(folder/f"{i:03}.wav",pcm)
                scores.append(dict(index=i,arm=name,estimated_boundary_spectral_rmse=float((p-tgt).square().mean().sqrt()),
                                   duration_error_seconds=float(abs(len(pcm)/rate-float(dur.sum())))))
    (out/"metrics.json").write_text(json.dumps(scores,indent=2))
    print("rendered held-out sentences",len(scores),flush=True)
if __name__=="__main__":main()
