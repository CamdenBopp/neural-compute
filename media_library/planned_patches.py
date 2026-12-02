"""Test a supplied 4x4 RGB plan with matched noise across free-running patch rollouts."""
import json
import math
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from PIL import Image

from . import patch_vocab as pv

OUT = pv.OUT.parent / "planned-patches-v1"


def layout(images):
    return images.reshape(-1,4,12,4,12,3).mean((2,4)).round().astype('uint8')


def features(plans,ids,y,x,enabled):
    full=plans[ids].reshape(-1,48)
    local=plans[ids,y//3,x//3]
    color=np.concatenate([full,local],axis=1).astype('f')/127.5-1
    return mx.array(np.concatenate([color*enabled[:,None],enabled[:,None]],axis=1).astype('f'))


class PlannerInput(nn.Module):
    def __init__(self,plan_width=52):
        super().__init__()
        self.embedding=nn.Embedding(257,16)
        self.layers=nn.Sequential(nn.Linear(130+plan_width,96),nn.ReLU(),nn.Linear(96,256))

    def __call__(self,neighbors,xy,plan):
        x=mx.concatenate([self.embedding(neighbors).reshape(len(xy),-1),xy,plan],axis=1)
        return self.layers(x)


def train(tokens,plans,indices,*,feature_fn=features,plan_width=52,out=OUT):
    rng=np.random.default_rng(616)
    mask_rng=np.random.default_rng(166)
    mx.random.seed(310)
    model=PlannerInput(plan_width)
    opt=optim.Adam(learning_rate=.002)
    def loss(m,n,pos,plan,t):
        return nn.losses.cross_entropy(m(n,pos,plan),t,reduction="mean")
    grad=nn.value_and_grad(model,loss)
    for epoch in range(pv.EPOCHS):
        order=rng.permutation(indices)
        for start in range(0,len(order),pv.BATCH):
            batch=order[start:start+pv.BATCH]
            ids=np.repeat(batch,pv.QUERIES)
            y,x=(rng.random((2,len(ids)))*12).astype(int)
            enabled=np.repeat(mask_rng.random(len(batch))>=.2,pv.QUERIES)
            _,g=grad(model,*pv.context(tokens,ids,y,x),feature_fn(plans,ids,y,x,enabled),
                     mx.array(tokens[ids,y,x].astype('i')))
            opt.update(model,g)
            mx.eval(model.parameters(),opt.state)
        print("Epoch",epoch+1,flush=True)
    model.save_weights(str(out/"model.safetensors"))
    restored=PlannerInput(plan_width)
    restored.load_weights(str(out/"model.safetensors"))
    return restored


def free_run(model,plans,enabled,*,feature_fn=features):
    parts=[]
    for start in range(0,len(plans),256):
        p=plans[start:start+256]
        ids=np.arange(len(p))
        buf=np.zeros((len(p),12,12),dtype='uint8')
        mx.random.seed(633+start)
        for y,x in np.ndindex(12,12):
            yy,xx=np.full(len(p),y),np.full(len(p),x)
            logits=model(*pv.context(buf,ids,yy,xx),feature_fn(p,ids,yy,xx,np.full(len(p),enabled)))
            buf[:,y,x]=np.asarray(mx.random.categorical(logits))
        parts.append(buf)
    return np.concatenate(parts)


def shuffled_cells(plans):
    rng=np.random.default_rng(987)
    altered=[]
    for plan in plans:
        cycle=rng.permutation(16)
        flat=plan.reshape(16,3).copy()
        flat[cycle]=flat[np.roll(cycle,1)]
        altered.append(flat.reshape(4,4,3))
    return np.stack(altered)


def main():
    OUT.mkdir(exist_ok=False)
    (OUT/"protocol.json").write_text(json.dumps(dict(layout="4x4 rounded RGB block means from target",
        mask_probability=.2,epochs=pv.EPOCHS,seed=310,draws_per_condition_per_photo=1,
        shuffle="independent 16-cell cycle per photo",rollout_seed=633,temperature=1,
        showcase_seed="984 + domain, three each",test="entire existing whole-image holdout"),indent=2))
    images,names,domains,held=pv.photos.load_data()
    ids,test=np.flatnonzero(~held),np.flatnonzero(held)
    book=np.load(pv.OUT/"vocabularies.npz")["patch12"]
    centers=mx.array(book,dtype=mx.float32)
    plans=np.empty((len(images),4,4,3),dtype='uint8')
    tokens=np.empty((len(images),12,12),dtype='uint8')
    for i in range(0,len(images),128):
        batch=images[i:i+128]
        plans[i:i+len(batch)]=layout(batch)
        tokens[i:i+len(batch)]=pv.encode(batch,"patch12",centers)
    model=train(tokens,plans,ids)
    target=images[test]
    p=plans[test]
    actual=tokens[test]
    del images,tokens,plans
    shuffled=shuffled_cells(p)
    showcase=np.concatenate([np.random.default_rng(984+d).choice(np.flatnonzero(domains[test]==d),3,replace=False) for d in range(3)])
    (OUT/"sources.json").write_text(json.dumps([names[test[i]] for i in showcase],indent=2))
    def expand(low,sampling):
        return np.stack([np.asarray(Image.fromarray(z).resize((48,48),sampling)) for z in low])
    smooth=expand(p,Image.Resampling.BICUBIC)
    rows=[target[showcase],expand(p[showcase],Image.Resampling.NEAREST),smooth[showcase]]
    labels=["Original","Supplied 4x4 layout","Just resize the layout (bicubic)"]
    metrics={}
    def score(out):
        err=(out.astype('f')-target)**2
        return dict(psnr=float(10*np.log10(255**2/err.mean())),
                    layout_mae=float(np.abs(layout(out).astype('f')-p).mean()))
    metrics["bicubic"]=score(smooth)
    for label,inp,on in [("correct",p,True),("shuffled",shuffled,True),("missing",p,False)]:
        # Score real next patches with true earlier patches for all test positions.
        total=0.
        for start in range(0,len(test),16):
            b=np.arange(start,min(start+16,len(test)))
            idx=np.repeat(b,144)
            y,x=np.tile(np.indices((12,12)).reshape(2,-1),(1,len(b)))
            logits=model(*pv.context(actual,idx,y,x),features(inp,idx,y,x,np.full(len(idx),on)))
            total+=float(nn.losses.cross_entropy(logits,mx.array(actual[idx,y,x].astype('i')),reduction="sum"))
        codes=free_run(model,inp,on)
        np.save(OUT/f"{label}-codes.npy",codes)
        out=pv.decode("patch12",book,codes)
        metrics[label]=score(out)
        metrics[label]["bits_per_real_patch"]=total/(len(test)*144*np.log(2))
        if label=="shuffled":
            rows.append(expand(inp[showcase],Image.Resampling.NEAREST))
            labels.append("Shuffled layout supplied")
            metrics[label]["mae_to_supplied_plan"]=float(np.abs(layout(out).astype('f')-inp).mean())
        rows.append(out[showcase])
        labels.append(f"Sampled patches: {label} layout")
        print(label,metrics[label],flush=True)
    pv.sheet(OUT/"comparison.png",rows,labels)
    (OUT/"results.json").write_text(json.dumps(dict(train=len(ids),test=len(test),updates=pv.EPOCHS*math.ceil(len(ids)/pv.BATCH),
        predictions=pv.EPOCHS*len(ids)*pv.QUERIES,scores=metrics),indent=2))


if __name__=="__main__":
    main()
