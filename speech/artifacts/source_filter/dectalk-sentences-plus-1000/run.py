import hashlib,json,sys
import numpy as np
import torch
from expand import root,parent,tok
sys.path.insert(0,str(parent))
from fit import SentenceVoice,inputs,spec,align_features,boundaries,cdist,words,base,frames,rate,hop,F,waveform,save_audio

def main():
    texts=json.loads((root/'manifest.json').read_text())
    checkpoint=parent/'sentence-voice.pt'
    refs={w:align_features(spec(base/'train'/f'{w}.wav')) for w in set().union(*(set(tok(s)) for s in texts))}
    count=sum(len(tok(s)) for s in texts)
    target=torch.empty(count,129,frames,dtype=torch.float16)
    duration=torch.empty(count)
    ids=[];flags=[];offset=0;corrected=0
    torch.set_num_threads(1)
    for i,text in enumerate(texts):
        y=spec(root/'teacher'/f'{i:04}.wav')
        sequence=[refs[w] for w in tok(text)]
        owners=np.repeat(np.arange(len(sequence)),list(map(len,sequence)))
        cost=cdist(np.concatenate(sequence),align_features(y))
        ends=boundaries(cost,owners)*2
        ends[-1]=y.shape[1]
        assert (np.diff(np.r_[0,ends])>0).all(),i
        chunks=y.tensor_split(ends[:-1].tolist(),dim=1)
        n=len(chunks)
        target[offset:offset+n]=torch.stack([F.interpolate(c[None],frames,mode='linear',align_corners=True)[0] for c in chunks])
        duration[offset:offset+n]=torch.tensor([c.shape[1]*hop/rate for c in chunks])
        a,b=inputs(text);ids.append(a);flags.append(b);offset+=n
        if (i+1)%200==0:print('aligned',i+1,flush=True)
    assert offset==count
    ids,flags=torch.cat(ids),torch.cat(flags)
    device='mps' if torch.backends.mps.is_available() else 'cpu'
    torch.manual_seed(1802)
    m=SentenceVoice()
    m.load_state_dict(torch.load(checkpoint,weights_only=True)['state'])
    m.to(device)
    optimizer=torch.optim.AdamW(m.parameters(),lr=.0002)
    steps=0
    for epoch in range(2):
        for batch in torch.randperm(count).split(48):
            p,d=m(ids[batch].to(device),flags[batch].to(device))
            loss=F.mse_loss(p,target[batch].float().to(device))+F.mse_loss(d,duration[batch].to(device))
            optimizer.zero_grad();loss.backward();optimizer.step()
            steps+=1
            if steps%200==0:print('update',steps,float(loss.detach().cpu()),flush=True)
        print('finished epoch',epoch+1,flush=True)
    m.cpu()
    torch.save(dict(state=m.state_dict(),steps=steps,epochs=2,training_sentences=len(texts),word_instances=count,
                    parent_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),device=device),root/'sentence-voice.pt')
    m.load_state_dict(torch.load(root/'sentence-voice.pt',weights_only=True)['state']);m.eval()
    old=json.loads((parent/'manifest.json').read_text())
    folder=root/'generated';folder.mkdir(exist_ok=True)
    with torch.no_grad():
        for i,r in enumerate(old):
            if r['split']!='test':continue
            p,d=m(*inputs(r['text']))
            spans=[F.interpolate(a[None],max(3,round(float(b)*rate/hop)),mode='linear',align_corners=True)[0] for a,b in zip(p,d)]
            full=torch.cat(spans,1)
            save_audio(folder/f'{i:03}.wav',waveform(full,(full.shape[1]-1)*hop/rate))
    print('checkpoint reloaded and 16 sentences rendered',flush=True)
if __name__=='__main__':main()
