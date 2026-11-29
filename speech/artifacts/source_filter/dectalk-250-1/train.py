"""Train a closed-vocabulary acoustic model from 250 DECtalk word recordings."""
from pathlib import Path
import json
import wave

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from scipy.io.wavfile import read, write

root = Path(__file__).resolve().parent
words = (root/"vocabulary.txt").read_text().split()
rate, fft, hop, frames = 11025, 256, 55, 96
window = torch.hann_window(fft)
torch.manual_seed(7102)
torch.set_num_threads(3)

def recording(path):
    sr, data = read(path)
    assert sr == rate and data.dtype == np.int16 and data.ndim == 1
    x = torch.from_numpy(data.astype(np.float32)/32768)
    active = torch.where(x.abs() > x.abs().max()*.002)[0]
    x = x[max(0,int(active[0])-hop):int(active[-1])+hop+1]
    spectrum = torch.stft(x, fft, hop, window=window, return_complex=True).abs()
    target = F.interpolate(torch.log1p(8*spectrum)[None], frames, mode="linear", align_corners=True)[0]
    return target, len(x)/rate

class WordVoice(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding = nn.Embedding(len(words),96)
        self.timeline = nn.Linear(96,48*24)
        self.acoustics = nn.Sequential(nn.Conv1d(48,96,5,padding=2),nn.GELU(),
                                       nn.Conv1d(96,96,5,padding=2),nn.GELU(),nn.Conv1d(96,fft//2+1,1))
        self.duration = nn.Linear(96,1)
    def forward(self,ids):
        emb = self.embedding(ids)
        timeline = self.timeline(emb).reshape(-1,48,24)
        timeline = F.interpolate(timeline,frames,mode="linear",align_corners=True)
        return self.acoustics(timeline),self.duration(emb).squeeze(1)

def waveform(spectrum, duration):
    samples = max(fft,round(float(duration)*rate))
    mag = F.interpolate(spectrum[None],1+samples//hop,mode="linear",align_corners=True)[0].clamp(0,9).expm1()/8
    phase = torch.polar(torch.ones_like(mag),torch.rand(mag.shape,generator=torch.Generator().manual_seed(190))*2*np.pi)
    for _ in range(48):
        x = torch.istft(mag*phase,fft,hop,window=window,length=samples)
        rebuilt = torch.stft(x,fft,hop,window=window,return_complex=True)
        phase = rebuilt/rebuilt.abs().clamp_min(1e-8)
    return torch.istft(mag*phase,fft,hop,window=window,length=samples).numpy()

def save_audio(path,x):
    assert np.isfinite(x).all() and np.max(abs(x))>.001
    write(path,rate,np.rint(np.clip(x,-1,1)*32767).astype(np.int16))

def main():
    train = [recording(root/"train"/(w+".wav")) for w in words]
    spectra = torch.stack([s for s,d in train])
    durations = torch.tensor([d for s,d in train])
    ids = torch.arange(len(words))
    model = WordVoice()
    optimizer = torch.optim.AdamW(model.parameters(),lr=.002)
    for step in range(1200):
        batch = torch.randperm(len(words))[:32]
        pred,length = model(batch)
        loss = F.mse_loss(pred,spectra[batch])+F.mse_loss(length,durations[batch])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if (step+1)%300==0: print(step+1,float(loss.detach()),flush=True)
    model.eval()
    torch.save(dict(state=model.state_dict(),words=words,steps=1200,seed=7102),root/"voice.pt")
    restored = WordVoice()
    restored.load_state_dict(torch.load(root/"voice.pt",weights_only=True)["state"])
    with torch.no_grad():
        pred,length = restored.eval()(ids)
        assert torch.equal(pred,model(ids)[0])
        test = torch.stack([recording(root/"test-rate"/(w+".wav"))[0] for w in words[::10]])
        def rmse(a,b): return float((a-b).square().mean().sqrt())
        metrics = dict(training_words=len(words),test_rate_words=len(test),steps=1200,
                       train_rmse=rmse(pred,spectra),test_rate_rmse=rmse(pred[::10],test),
                       test_rate_mean_baseline_rmse=rmse(spectra.mean(0),test),
                       duration_train_mae_seconds=float((length-durations).abs().mean()))
        folder=root/"generated"
        folder.mkdir(exist_ok=True)
        utterances={}
        for i,w in enumerate(words):
            utterances[w]=waveform(pred[i],length[i])
            save_audio(folder/(w+".wav"),utterances[w])
        sentence=np.concatenate([part for w in ("kay","can","see","me") for part in (utterances[w],np.zeros(hop*4))])
        save_audio(root/"kay-can-see-me.wav",sentence)
        (root/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")
        print(metrics,flush=True)

if __name__=="__main__":
    main()
