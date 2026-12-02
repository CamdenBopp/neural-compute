"""Compare fixed-length color and edge guidance packets for the patch generator."""
import json
import math

import mlx.core as mx
import numpy as np
from PIL import Image

from . import planned_patches as pp
from . import patch_vocab as pv


OUT=pv.OUT.parent/"outline-plans-v1"
ARMS=("color","outline","lightdark")
LUMA=np.array([.2126,.7152,.0722],dtype=np.float32)


def gradients(y):
    dx=np.diff(y,axis=2,append=y[:,:,-1:])
    dy=np.diff(y,axis=1,append=y[:,-1:])
    return np.hypot(dx,dy)


def encode_plans(a):
    mean=pp.layout(a).reshape(len(a),48)
    levels=np.rint(mean.astype('f')*31/255).astype('uint8')
    quant=np.rint(levels.astype('f')*255/31).astype('uint8')
    y=a.astype('f')@LUMA
    def pool4(v):
        return v.reshape(-1,12,4,12,4).mean((2,4))
    edge=(pool4(gradients(y))>20)
    reference=(quant.reshape(-1,4,4,3)@LUMA).repeat(3,1).repeat(3,2)
    light=pool4(y)>reference
    # Verify actual wire length; training uses decoded values for fast indexing.
    shifts=np.arange(4,-1,-1)
    fivebits=((levels[:,:,None]>>shifts)&1).reshape(len(a),240)
    plans={}
    for name,mask in [("color",np.zeros_like(edge)),("outline",edge),("lightdark",light)]:
        bits=mask.reshape(len(a),144)
        if name!="color":
            packet=np.packbits(np.concatenate([fivebits,bits],axis=1),axis=1)
            assert packet.shape==(len(a),48)
        colors=mean if name=="color" else quant
        plans[name]=np.concatenate([colors,bits.astype('uint8')],axis=1)
    return plans


def features(plans,ids,y,x,enabled):
    plan=plans[ids]
    rgb=plan[:,:48].astype('f')/127.5-1
    row=np.arange(len(ids))
    local=rgb.reshape(-1,4,4,3)[row,y//3,x//3]
    bits=plan[:,48:].astype('f')
    dy,dx=np.indices((3,3)).reshape(2,-1)-1
    yy=(y[:,None]+dy).clip(0,11)
    xx=(x[:,None]+dx).clip(0,11)
    neighborhood=bits[row[:,None],12*yy+xx]
    f=np.concatenate([rgb,local,bits,neighborhood],axis=1)*enabled[:,None]
    return mx.array(np.column_stack([f,enabled]).astype('f'))


def half_grad(a):
    y=a.astype('f')@LUMA
    return gradients(y.reshape(-1,24,2,24,2).mean((2,4))).reshape(-1,576)


def score(output,target):
    err=np.mean((output.astype('f')-target)**2,axis=(1,2,3))
    a,b=half_grad(output),half_grad(target)
    a-=a.mean(1,keepdims=True)
    b-=b.mean(1,keepdims=True)
    denom=np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)
    # Constant maps have no edge localization evidence; assign zero correlation.
    corr=np.divide((a*b).sum(1),denom,out=np.zeros_like(denom),where=denom>0)
    return err,corr


def main():
    OUT.mkdir(exist_ok=False)
    protocol=dict(bits=384,train_seed=310,arms=list(ARMS),epochs=pv.EPOCHS,
        edge="Mean forward luminance gradient magnitude >20/255 per 4x4 patch",
        lightdark="Mean patch luminance above its transmitted coarse cell luminance",
        shuffle="per-photo random permutation of 144 bits; RGB fixed",
        metrics=["pooled pixel PSNR","mean held-out correlation of 24x24 gradient magnitudes"],
        sampling="temperature 1, same seed per batch as planned_patches, one draw per photo")
    (OUT/"protocol.json").write_text(json.dumps(protocol,indent=2))
    images,names,domains,held=pv.photos.load_data()
    train,test=np.flatnonzero(~held),np.flatnonzero(held)
    book=np.load(pv.OUT/"vocabularies.npz")["patch12"]
    centers=mx.array(book,dtype=mx.float32)
    tokens=np.empty((len(images),12,12),dtype='uint8')
    plans={a:np.empty((len(images),192),dtype='uint8') for a in ARMS}
    for i in range(0,len(images),128):
        batch=images[i:i+128]
        tokens[i:i+len(batch)]=pv.encode(batch,"patch12",centers)
        for name,packet in encode_plans(batch).items():
            plans[name][i:i+len(batch)]=packet
    target=images[test]
    del images
    chosen=np.concatenate([np.random.default_rng(984+d).choice(np.flatnonzero(domains[test]==d),3,replace=False) for d in range(3)])
    (OUT/"sources.json").write_text(json.dumps([names[test[i]] for i in chosen],indent=2))
    measures={}
    per_image={}
    panels=[target[chosen]]
    labels=["Original"]
    def record(label,output):
        err,corr=score(output,target)
        per_image[label]=(err,corr)
        measures[label]={"psnr":float(10*np.log10(255**2/err.mean())),"edge_correlation":float(corr.mean())}
        panels.append(output[chosen])
        labels.append(label)
    smooth=np.stack([np.array(Image.fromarray(p[:48].reshape(4,4,3)).resize((48,48),Image.Resampling.BICUBIC))
                     for p in plans["color"][test]])
    record("Bicubic color",smooth)
    for name in ARMS:
        folder=OUT/name
        folder.mkdir()
        print("Training",name,flush=True)
        model=pp.train(tokens,plans[name],train,feature_fn=features,plan_width=205,out=folder)
        supplied=plans[name][test]
        if name=="outline":
            bitmap=supplied[chosen,48:].reshape(-1,12,12).repeat(4,1).repeat(4,2)
            panels.append(np.repeat(bitmap[:,:,:,None]*255,3,axis=3))
            labels.append("Supplied contrast edges")
        for label in ([name,"outline-shuffled"] if name=="outline" else [name]):
            inp=supplied.copy()
            if label=="outline-shuffled":
                inp[:,48:]=np.random.default_rng(987).permuted(inp[:,48:],axis=1)
                assert np.array_equal(inp[:,48:].sum(1),supplied[:,48:].sum(1))
            codes=pp.free_run(model,inp,True,feature_fn=features)
            np.save(OUT/f"{label}-codes.npy",codes)
            record(label,pv.decode("patch12",book,codes))
            print(label,measures[label],flush=True)
    pv.sheet(OUT/"comparison.png",panels,labels)
    pairs={}
    for baseline in ["color","outline-shuffled","lightdark","Bicubic color"]:
        base_err,base_corr=per_image[baseline]
        new_err,new_corr=per_image["outline"]
        diff=new_corr-base_corr
        boot=np.random.default_rng(112).integers(len(diff),size=(1000,len(diff)))
        pairs[baseline]=dict(fraction_lower_pixel_error=float((new_err<base_err).mean()),
            mean_edge_gain=float(diff.mean()),paired_photo_bootstrap_95=np.quantile(diff[boot].mean(1),[.025,.975]).tolist())
    (OUT/"results.json").write_text(json.dumps(dict(train=len(train),test=len(test),updates=pv.EPOCHS*math.ceil(len(train)/pv.BATCH),
        metrics=measures,outline_vs=pairs),indent=2))


if __name__=="__main__":
    main()
