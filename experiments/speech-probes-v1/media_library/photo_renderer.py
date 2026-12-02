"""Fine-tune the shape renderer and a matched scratch control on real RGB patches."""
import csv
import json
from pathlib import Path

import mlx.core as mx
import mlx.optimizers as optim
import numpy as np
from PIL import Image, ImageDraw, ImageOps

PROJECT = Path(__file__).resolve().parents[1]
OUT = PROJECT / "artifacts/photo-renderer"
DATA = OUT / "data"
INITIAL = PROJECT / "artifacts/executable/shapes-sounds-16k/raw-coordinate-fit-4096/16384-7101/weights.npz"
SOURCES = ["train", "valid", "test", "flowers", "eurosat"]
DOMAINS = ["Open Images", "Flowers", "EuroSAT"]
NEIGHBORS = np.arange(-1, 2)
PHASE = np.eye(4, dtype=np.float32)


def load_data():
    # Retain source URLs and content hashes. A repeated Flickr photo ID or exact
    # target cannot occur on both sides of the split, even across archives.
    seen_pixels, seen_ids = set(), set()
    targets, names, domains, held = [], [], [], []
    for source in SOURCES:
        raw = np.memmap(DATA / f"{source}.rgb", dtype=np.uint8, mode="r").reshape(-1,48,48,3)
        keep = []
        with (DATA / f"{source}.csv").open() as file:
            rows = list(csv.DictReader(file))
        assert len(rows) == len(raw)
        for i, row in enumerate(rows):
            name, digest = row["source"], row["sha256"]
            key = name.rsplit("/",1)[-1].split("_")[0] if source != "eurosat" else name
            if key in seen_ids or digest in seen_pixels:
                continue
            seen_ids.add(key)
            seen_pixels.add(digest)
            names.append(name)
            keep.append(i)
            domains.append(1 if source == "flowers" else 2 if source == "eurosat" else 0)
            held.append(int(digest[:8],16) % 100 == 0)
        targets.append(raw[keep])
    return np.concatenate(targets), names, np.array(domains), np.array(held)


def query(thumb, ids, y, x):
    # Integer 4x4 block means determine the conditioning thumbnail. A local
    # 3x3 neighborhood, subpixel phase and XY replace the old shape descriptors.
    cy, cx = y//4, x//4
    ys = (cy[:,None] + NEIGHBORS).clip(0,11)
    xs = (cx[:,None] + NEIGHBORS).clip(0,11)
    patch = thumb[ids[:,None,None],ys[:,:,None],xs[:,None,:]].astype(np.float32)/255
    fy = ((y%4 - 1.5)/4).astype(np.float32)
    fx = ((x%4 - 1.5)/4).astype(np.float32)
    row = np.arange(len(x))
    iy, ix = 1 + np.sign(fy).astype(int), 1 + np.sign(fx).astype(int)
    wy, wx = abs(fy[:,None]), abs(fx[:,None])
    base = ((1-wy)*((1-wx)*patch[:,1,1] + wx*patch[row,1,ix])
            + wy*((1-wx)*patch[row,iy,1] + wx*patch[row,iy,ix]))
    xy = np.stack([x,y],axis=1).astype(np.float32)/47
    features = np.concatenate([patch.reshape(-1,27),PHASE[y%4],PHASE[x%4],xy],axis=1)
    return features, base


# Only offsets earlier in raster order are visible to the coarse generator.
CAUSAL_Y = np.array([-2,-2,-2,-1,-1,-1,-1,0,0])
CAUSAL_X = np.array([-1,0,1,-2,-1,0,1,-2,-1])


def causal_query(thumb, ids, y, x):
    ys = y[:,None] + CAUSAL_Y
    xs = x[:,None] + CAUSAL_X
    valid = (ys>=0) & (xs>=0) & (xs<12)
    patch = thumb[ids[:,None],ys.clip(0,11),xs.clip(0,11)].astype('f')/255
    patch[~valid] = .5
    left, above = patch[:,8], patch[:,5]
    base = (left+above)/2
    base[y==0] = left[y==0]
    base[x==0] = above[x==0]
    flags = np.concatenate([-PHASE[y%4],-PHASE[x%4]],axis=1)
    features = np.concatenate([patch.reshape(-1,27),flags,np.stack([x,y],axis=1).astype('f')/11],axis=1)
    return features,base


def predict(p, features, base):
    w,b,v,c,u,d = p
    hidden = mx.maximum(features@w+b,0)
    hidden = mx.maximum(hidden@v+c,0)
    return base + 0.1*(hidden@u+d)


def loss(p, x, base, target):
    return mx.mean((predict(p,x,base)-target)**2)


def train(images, thumb, indices, small_pool=None, *, detail=query, coarse=causal_query, extra_inputs=0, out=OUT):
    rng = np.random.default_rng(7101)
    shape = [mx.array(a) for a in np.load(INITIAL).values()]
    controls = [mx.array((rng.normal(size=a.shape)*np.sqrt(2/a.shape[0])).astype('f'))
                if a.ndim == 2 else mx.zeros(a.shape) for a in shape]
    models = {"tuned":shape, "scratch":controls}
    if extra_inputs:
        shape = [mx.concatenate([shape[0], mx.zeros((extra_inputs,shape[0].shape[1]))]), *shape[1:]]
        models = {"tuned":shape}
    if small_pool is not None:
        models = {"ten_percent":shape}
    optimizers = {name:optim.Adam(learning_rate=.002) for name in models}
    grad = mx.value_and_grad(loss)
    for epoch in range(5):
        order = rng.permutation(indices)
        if small_pool is not None:
            # Same number of updates and pixel samples; cycle the smaller pool.
            order = small_pool[order % len(small_pool)]
        for offset in range(0,len(order),256):
            ids = np.repeat(order[offset:offset+256],8)
            y,x = rng.integers(48,size=(2,len(ids)))
            features,base = detail(thumb,ids,y,x)
            target = images[ids,y,x].astype('f')/255
            coarse_ids = ids[::2]
            cy,cx = rng.integers(12,size=(2,len(coarse_ids)))
            causal,prior = coarse(thumb,coarse_ids,cy,cx)
            batch = [mx.array(np.concatenate(pair)) for pair in (
                (features,causal),(base,prior),(target,thumb[coarse_ids,cy,cx].astype('f')/255))]
            for name, model in models.items():
                _,grads = grad(model,*batch)
                optimizer = optimizers[name]
                models[name] = optimizer.apply_gradients({"params":grads},{"params":model})["params"]
                mx.eval(models[name],optimizer.state)
        print(",".join(models),"completed epoch",epoch+1,flush=True)
        for name,model in models.items():
            np.savez(out / f"{name}.npz",*[np.array(a) for a in model])
    return {**models, "frozen":shape}


def evaluate(images, thumb, domains, names, held, models, *, detail=query, out=OUT):
    grid = np.indices((48,48)).reshape(2,-1)
    stats, examples = {}, []
    for domain, label in enumerate(DOMAINS):
        indices = np.flatnonzero(held & (domains==domain))
        chosen = set(np.random.default_rng(903+domain).choice(indices,4,replace=False))
        errors = {}
        for offset in range(0,len(indices),8):
            group = indices[offset:offset+8]
            ids = np.repeat(group,48*48)
            y,x = np.tile(grid,(1,len(group)))
            feat,b = detail(thumb,ids,y,x)
            arrays = {name:np.array(predict(p,mx.array(feat),mx.array(b))).reshape(-1,48,48,3).clip(0,1)
                      for name,p in models.items()}
            def resize(i,method):
                return Image.fromarray(thumb[i]).resize((48,48),method)
            arrays["bicubic"] = np.stack([np.asarray(resize(i,Image.Resampling.BICUBIC)) for i in group])/255
            arrays["bilinear"] = b.reshape(-1,48,48,3)
            for name, a in arrays.items():
                delta = a - images[group].astype('f')/255
                errors.setdefault(name,[]).extend(np.mean(delta**2,axis=(1,2,3)).tolist())
            for j,i in enumerate(group):
                if i in chosen:
                    examples.append((label,names[i],[resize(i,Image.Resampling.NEAREST),
                        Image.fromarray(np.uint8(np.rint(arrays["bicubic"][j]*255))),
                        Image.fromarray(np.uint8(np.rint(arrays["tuned"][j]*255))),Image.fromarray(images[i])]))
        stats[label] = {"train":int(np.sum((~held)&(domains==domain))),"test":len(indices),
                        "pooled_psnr_db":{n:float(-10*np.log10(np.mean(v))) for n,v in errors.items()},
                        "fraction_tuned_beats_bicubic":float(np.mean(np.array(errors["tuned"])<errors["bicubic"]))}
    (out/"scores.json").write_text(json.dumps(stats,indent=2))
    canvas = Image.new("RGB",(620,26+154*len(examples)),"white")
    draw = ImageDraw.Draw(canvas)
    for j,s in enumerate(["12px input","Bicubic","Shape renderer","48px target"]):
        draw.text((155*j+6,6),s,fill="black")
    with (out/"gallery-sources.tsv").open("w") as f:
        for i,(label,source,panels) in enumerate(examples):
            f.write(f"{i+1}\t{label}\t{source}\n")
            for j,panel in enumerate(panels):
                canvas.paste(panel.resize((144,144),Image.Resampling.NEAREST),(155*j,26+154*i))
    canvas.save(out/"held-out.png")
    print(json.dumps(stats,indent=2),flush=True)


def estimate(model,buf,ids,y,x,coarse=causal_query):
    f,b = coarse(buf,ids,y,x)
    out = np.array(predict(model,mx.array(f),mx.array(b)))
    brightness = np.minimum((b.mean(1)*5).astype(int),4)
    contrast = np.abs(f[:,15:18]-f[:,24:27]).mean(1)
    buckets = 4*brightness + np.digitize(contrast,[.04,.10,.22])
    return out,buckets,b


def sample_thumbnails(model,first,errors,n,rng, *, coarse=causal_query):
    # Dedicated first-pixel distribution: no local context exists at (0,0).
    buf = np.zeros((n,12,12,3),dtype=np.uint8)
    buf[:,0,0] = first[rng.integers(len(first),size=n)]
    rows = np.arange(n)
    for y,x in np.ndindex(12,12):
        if (y,x)==(0,0):
            continue
        pred,bucket,_ = estimate(model,buf,rows,np.full(n,y),np.full(n,x),coarse)
        delta = np.stack([errors[i][rng.integers(len(errors[i]))] for i in bucket])
        buf[:,y,x] = np.rint((pred+delta).clip(0,1)*255).astype(np.uint8)
    return buf


def sample_images(model,first,errors,n,rng, *, detail=query, coarse=causal_query):
    buf = sample_thumbnails(model,first,errors,n,rng,coarse=coarse)
    rows = np.arange(n)
    canvas = Image.new("RGB",(6*148,((n+5)//6)*148),"white")
    grid = np.indices((48,48)).reshape(2,-1)
    for i in rows:
        f,b = detail(buf,np.full(48*48,i),*grid)
        rgb = np.array(predict(model,mx.array(f),mx.array(b))).reshape(48,48,3)
        panel = Image.fromarray(np.uint8(np.rint(rgb.clip(0,1)*255)))
        canvas.paste(panel.resize((144,144),Image.Resampling.NEAREST),((i%6)*148,(i//6)*148))
    return canvas


def generate(thumb, train_ids, test_ids, models, *, detail=query, coarse=causal_query, out=OUT):
    # Sample innovations from training prediction errors within bins of local
    # brightness and contrast. Each draw contributes one RGB vector only.
    rng = np.random.default_rng(229)
    errors = [[] for _ in range(20)]
    for start in range(0,len(train_ids),2048):
        ids = np.repeat(train_ids[start:start+2048],2)
        y,x = rng.integers(12,size=(2,len(ids)))
        pred,bucket,_ = estimate(models["tuned"],thumb,ids,y,x,coarse)
        delta = thumb[ids,y,x].astype('f')/255-pred
        for i in range(20):
            errors[i].append(delta[bucket==i])
    errors = [np.concatenate(e) for e in errors]
    sample_images(models["tuned"],thumb[train_ids,0,0],errors,24,np.random.default_rng(229),detail=detail,coarse=coarse).save(out/"seeded-samples.png")
    # Preserve the empirical sampler for later inference without the corpus.
    np.savez_compressed(out/"coarse-sampler.npz",first=thumb[train_ids,0,0],**{
        f"bucket{i}":v for i,v in enumerate(errors)})
    totals = np.zeros(2)
    for start in range(0,len(test_ids),64):
        ids = np.repeat(test_ids[start:start+64],144)
        y,x = np.tile(np.indices((12,12)).reshape(2,-1),(1,len(ids)//144))
        pred,_,baseline = estimate(models["tuned"],thumb,ids,y,x,coarse)
        target = thumb[ids,y,x].astype('f')/255
        totals += [np.sum((a.clip(0,1)-target)**2) for a in (pred,baseline)]
    metric = -10*np.log10(totals/(len(test_ids)*144*3))
    (out/"causal-scores.json").write_text(json.dumps(dict(zip(
        ["held_out_next_color_psnr","neighbor_average_psnr"],metric)),indent=2))


def run_experiment():
    images,names,domains,held = load_data()
    thumb = np.empty((len(images),12,12,3),dtype='uint8')
    for start in range(0,len(images),512):
        batch = images[start:start+512]
        thumb[start:start+len(batch)] = np.rint(batch.reshape(-1,12,4,12,4,3).mean(axis=(2,4)))
    print("Training",int((~held).sum()),"testing",int(held.sum()),flush=True)
    training_ids = np.flatnonzero(~held)
    models = train(images,thumb,training_ids)
    pool = np.random.default_rng(910).choice(training_ids,len(training_ids)//10,replace=False)
    small = train(images,thumb,np.arange(len(training_ids)),small_pool=pool)
    models["ten_percent"] = small["ten_percent"]
    evaluate(images,thumb,domains,names,held,models)
    generate(thumb,np.flatnonzero(~held),np.flatnonzero(held),models)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    task = parser.add_mutually_exclusive_group()
    task.add_argument("--photo",type=Path,help="Reconstruct an image via a 12px center-crop thumbnail")
    task.add_argument("--sample",type=int,help="Number of images to generate from the saved model and sampler")
    parser.add_argument("--seed",type=int,default=229)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    if args.photo is None and args.sample is None:
        run_experiment()
    else:
        if args.output is None:
            parser.error("--output is required for rendering")
        model = [mx.array(a) for a in np.load(OUT/"tuned.npz").values()]
        if args.photo:
            image = ImageOps.fit(ImageOps.exif_transpose(Image.open(args.photo)).convert("RGB"),(48,48),method=Image.Resampling.LANCZOS)
            coarse = np.rint(np.asarray(image).reshape(1,12,4,12,4,3).mean((2,4))).astype(np.uint8)
            f,b = query(coarse,np.zeros(48*48,dtype=int),*np.indices((48,48)).reshape(2,-1))
            rgb = np.array(predict(model,mx.array(f),mx.array(b))).reshape(48,48,3)
            result = Image.fromarray(np.uint8(np.rint(rgb.clip(0,1)*255)))
        else:
            if args.sample < 1:
                parser.error("--sample must be positive")
            with np.load(OUT/"coarse-sampler.npz") as bank:
                result = sample_images(model,bank["first"],[bank[f"bucket{i}"] for i in range(20)],
                                       args.sample,np.random.default_rng(args.seed))
        result.save(args.output)
