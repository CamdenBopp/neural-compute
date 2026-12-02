"""Matched categorical pixel and patch generators on the existing photo split."""
import json
import math
import time
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from PIL import Image, ImageDraw

from . import photo_renderer as photos

OUT = photos.OUT / "patch-vocab-v1"
K = 256
ARMS = ("pixel48","pixel12","patch12")
EPOCHS = 3
BATCH = 256
QUERIES = 8


def blocks(a):
    return a.reshape(-1,12,4,12,4,3).transpose(0,1,3,2,4,5).reshape(-1,12,12,48)


def reassemble(b):
    return b.reshape(-1,12,12,4,4,3).transpose(0,1,3,2,4,5).reshape(-1,48,48,3)


def nearest(x, c):
    x=mx.array(x,dtype=mx.float32)
    return np.asarray(mx.argmin(mx.sum(c*c,axis=1)-2*(x@c.T),axis=1)).astype(np.uint8)


def codebook(points):
    rng=np.random.default_rng(511)
    centers=points[rng.choice(len(points),K,replace=False)].astype('f')
    for _ in range(12):
        total=np.zeros_like(centers)
        counts=np.zeros(K,dtype=int)
        gpu=mx.array(centers)
        for offset in range(0,len(points),8192):
            batch=points[offset:offset+8192]
            labels=nearest(batch,gpu)
            counts+=np.bincount(labels,minlength=K)
            np.add.at(total,labels,batch)
        centers=total/np.maximum(counts[:,None],1)
        centers[counts==0]=points[rng.integers(len(points),size=(counts==0).sum())]
        centers=centers.astype('f')
    return np.rint(centers).clip(0,255).astype('uint8')


def encode(images, arm, centers, lut=None):
    if arm=="patch12":
        return nearest(blocks(images).reshape(-1,48),centers).reshape(-1,12,12)
    if arm=="pixel12":
        images=blocks(images).reshape(-1,12,12,16,3).mean(3).round().astype('uint8')
    r,g,b=np.moveaxis(images//8,-1,0)
    return lut[r,g,b]


def pixel_lookup(centers):
    axes=np.arange(32)*8+3.5
    points=np.stack(np.meshgrid(axes,axes,axes,indexing='ij'),-1).reshape(-1,3)
    return nearest(points,centers).reshape(32,32,32)


def make_tokens(images, train):
    rng=np.random.default_rng(223)
    ids=rng.choice(train,131072,replace=False)
    y,x=rng.integers(12,size=(2,len(ids)))*4
    patch=images[ids[:,None,None],y[:,None,None]+np.arange(4)[None,:,None],x[:,None,None]+np.arange(4)]
    points={"patch12":patch.reshape(-1,48),"pixel12":patch.mean((1,2)).round().astype('uint8'),
            "pixel48":patch[np.arange(len(ids)),rng.integers(4,size=len(ids)),rng.integers(4,size=len(ids))]}
    books={}
    tokens={}
    # Quantize RGB onto 32 levels per channel before nearest-code lookup in the
    # two pixel arms. Patch distances use all 48 source values directly.
    for arm in ARMS:
        start=time.monotonic()
        books[arm]=codebook(points[arm])
        centers=mx.array(books[arm],dtype=mx.float32)
        side=48 if arm=="pixel48" else 12
        ts=np.empty((len(images),side,side),dtype=np.uint8)
        lut=pixel_lookup(centers) if arm!="patch12" else None
        for k in range(0,len(images),128):
            a=images[k:k+128]
            ts[k:k+len(a)]=encode(a,arm,centers,lut)
        tokens[arm]=ts
        print("Encoded",arm,round(time.monotonic()-start,1),"seconds",flush=True)
    np.savez(OUT/"vocabularies.npz",**books)
    return books,tokens


def context(tokens, ids, y, x):
    side=tokens.shape[1]
    far=side//4
    dy=np.array([0,0,-1,-1,-1,-2,-far,0])
    dx=np.array([-1,-2,-1,0,1,0,0,-far])
    yy=y[:,None]+dy
    xx=x[:,None]+dx
    valid=(yy>=0)&(xx>=0)&(xx<side)
    neighbors=np.where(valid,tokens[ids[:,None],yy.clip(0,side-1),xx.clip(0,side-1)].astype(np.int32),K)
    xy=np.stack([x,y],axis=1).astype('f')/(side-1)
    return mx.array(neighbors.astype(np.int32)),mx.array(xy)


class NextCode(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding=nn.Embedding(K+1,16)
        self.layers=nn.Sequential(nn.Linear(8*16+2,96),nn.ReLU(),nn.Linear(96,K))

    def __call__(self,neighbors,xy):
        return self.layers(mx.concatenate([self.embedding(neighbors).reshape(len(xy),-1),xy],axis=1))


def objective(model,neighbors,xy,target):
    return nn.losses.cross_entropy(model(neighbors,xy),target,reduction="mean")


def train_model(arm,tokens,train):
    rng=np.random.default_rng(616)
    mx.random.seed(310)
    model=NextCode()
    opt=optim.Adam(learning_rate=.002)
    grad=nn.value_and_grad(model,objective)
    start=time.monotonic()
    for epoch in range(EPOCHS):
        order=rng.permutation(train)
        for i in range(0,len(order),BATCH):
            ids=np.repeat(order[i:i+BATCH],QUERIES)
            y,x=(rng.random((2,len(ids)))*tokens.shape[1]).astype(int)
            ls,g=grad(model,*context(tokens,ids,y,x),mx.array(tokens[ids,y,x].astype(np.int32)))
            opt.update(model,g)
            mx.eval(model.parameters(),opt.state,ls)
        print(arm,"epoch",epoch+1,flush=True)
    model.save_weights(str(OUT/f"{arm}.safetensors"))
    # Subsequent measurement uses a reloaded checkpoint.
    loaded=NextCode()
    loaded.load_weights(str(OUT/f"{arm}.safetensors"))
    return loaded,time.monotonic()-start


def decode(arm,book,codes):
    rgb=book[codes]
    if arm=="patch12":
        return reassemble(rgb)
    if arm=="pixel12":
        return np.stack([np.array(Image.fromarray(im).resize((48,48),Image.Resampling.BICUBIC)) for im in rgb])
    return rgb


def sheet(filename,rows,labels):
    scale=96
    canvas=Image.new("RGB",(len(rows[0])*scale,len(rows)*(scale+22)),"white")
    draw=ImageDraw.Draw(canvas)
    for j,(row,label) in enumerate(zip(rows,labels)):
        draw.text((2,j*(scale+22)+3),label,fill="black")
        for i,im in enumerate(row):
            canvas.paste(Image.fromarray(im).resize((scale,scale),Image.Resampling.NEAREST),
                         (i*scale,j*(scale+22)+22))
    canvas.save(OUT/filename)


def main():
    OUT.mkdir(exist_ok=False)
    (OUT/"protocol.json").write_text(json.dumps(dict(vocabulary=K,epochs=EPOCHS,images_per_batch=BATCH,
        queries_per_image=QUERIES,free_seed=633,draws=96,temperature=1.0,
        fit_patches_per_book=131072,arms=ARMS),indent=2))
    images,names,domains,held=photos.load_data()
    train,test=np.flatnonzero(~held),np.flatnonzero(held)
    print("Images",len(train),len(test),flush=True)
    books,tokens=make_tokens(images,train)
    showcase=np.concatenate([np.random.default_rng(984+d).choice(test[domains[test]==d],3,replace=False) for d in range(3)])
    (OUT/"sources.json").write_text(json.dumps([names[i] for i in showcase],indent=2))
    recon=[images[showcase]]
    results={}
    samples={}
    for arm in ARMS:
        ts,book=tokens[arm],books[arm]
        model,elapsed=train_model(arm,ts,train)
        decoded=decode(arm,book,ts[test])
        mse=((decoded.astype('f')-images[test])**2).mean((1,2,3))
        scores={domain:float(10*np.log10(255**2/mse[domains[test]==d].mean())) for d,domain in enumerate(photos.DOMAINS)}
        scores["pooled"]=float(10*np.log10(255**2/mse.mean()))
        recon.append(decode(arm,book,ts[showcase]))
        # Compare predictive bits/token against a trained frequency-only encoder.
        freq=np.ones(K)
        for chunk in np.array_split(train,120):
            freq+=np.bincount(ts[chunk].ravel(),minlength=K)
        prob=freq/freq.sum()
        rng=np.random.default_rng(782)
        ids=np.repeat(test,64)
        y,x=(rng.random((2,len(ids)))*ts.shape[1]).astype(int)
        target=ts[ids,y,x]
        nats=0.
        for i in range(0,len(ids),2048):
            sl=slice(i,i+2048)
            nats+=float(objective(model,*context(ts,ids[sl],y[sl],x[sl]),mx.array(target[sl].astype('i'))))*len(ids[sl])
        side=ts.shape[1]
        buf=np.zeros((96,side,side),dtype='uint8')
        mx.random.seed(633)
        for y,x in np.ndindex(side,side):
            logits=model(*context(buf,np.arange(len(buf)),np.full(len(buf),y),np.full(len(buf),x)))
            buf[:,y,x]=np.asarray(mx.random.categorical(logits))
        samples[arm]=decode(arm,book,buf)
        results[arm]=dict(train_seconds=elapsed,updates=EPOCHS*math.ceil(len(train)/BATCH),
            training_predictions=EPOCHS*len(train)*QUERIES,tokens_per_image=side**2,
            bits_per_token=nats/len(ids)/np.log(2),frequency_only_bits=float(-np.log2(prob[target]).mean()),
            reconstruction_psnr=scores)
        (OUT/"scores.json").write_text(json.dumps(results,indent=2))
    sheet("reconstruction.png",recon,["Real photos","One color per pixel","One color per 4x4 region, resized","One learned 4x4 patch per region"])
    for k in range(0,24,8):
        sheet(f"generated-{k//8+1}.png",[samples[a][k:k+8] for a in ARMS],list(ARMS))
    np.savez_compressed(OUT/"samples.npz",**samples)
    print(json.dumps(results,indent=2),flush=True)


if __name__=="__main__":
    main()
