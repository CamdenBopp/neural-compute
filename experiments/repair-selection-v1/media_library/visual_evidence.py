"""Fit a coordinate map from paired pictures, with separate exact image verification."""
import json
import os
import re
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image


def grid(shape):
    h,w = shape[:2]
    y,x = np.indices((h,w))
    return np.stack([x/max(w-1,1),y/max(h-1,1),np.ones_like(x)],axis=-1)


def warp(pixels, affine):
    h,w = pixels.shape[:2]
    xy = grid(pixels.shape) @ affine
    x,y = np.rint(xy * [w-1,h-1]).astype(int).transpose(2,0,1)
    return pixels[y.clip(0,h-1),x.clip(0,w-1)]


def fit_map(pairs):
    destinations, sources = [], []
    for original,expected in pairs:
        # Unique color matches identify point correspondences without naming an operation.
        def colors(a):
            return a.reshape(-1,3).astype(np.int64) @ [65536,256,1]
        a,idx,counts = np.unique(colors(original),return_index=True,return_counts=True)
        _,ia,ib = np.intersect1d(a[counts==1],colors(expected),return_indices=True)
        coords = grid(original.shape).reshape(-1,3)
        destinations.append(coords[ib])
        sources.append(coords[idx[counts==1][ia],:2])
    coef,_,rank,_ = np.linalg.lstsq(np.concatenate(destinations),np.concatenate(sources),rcond=None)
    if rank!=3:
        raise ValueError("Examples need at least three non-collinear identifiable pixels")
    return coef


def teach_pairs(lesson, manifest, store, model, ask):
    spec = json.loads(manifest.read_text())
    name=spec["name"]
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,31}",name) or name in {"original","disabled"} or name not in re.findall(r"[a-z0-9-]+",lesson.lower()):
        raise ValueError("Supply a distinct skill name matching the lesson")
    seen=set()
    def load(rows):
        result=[]
        for left,right in rows:
            with Image.open(manifest.parent/left) as im:
                a=np.asarray(im.convert("RGB"))
            with Image.open(manifest.parent/right) as im:
                b=np.asarray(im.convert("RGB"))
            if a.shape!=b.shape or a.tobytes() in seen:
                raise ValueError("Use same-size pairs with distinct source pictures")
            seen.add(a.tobytes())
            result.append((a,b))
        if not result:
            raise ValueError("Supply training and verification pairs")
        return result
    train=load(spec["train"])
    check=load(spec["verify"])
    store.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="paired-",dir=store))
    log=[]
    proposal=ask(model,'Choose a candidate family for the requested behavior. pixel_rgb predicts output color from input color at the same position. coordinate_affine fits an affine resampling map. coordinate_field can grow a piecewise linear coordinate map for geometric folds or other spatial remapping. Return only JSON {"family":"coordinate_affine" or "coordinate_field" or "pixel_rgb" or "unsupported"}.',lesson,log)
    report={"lesson":lesson,"proposal":proposal,"installed":False,"manifest":str(manifest.resolve())}
    (run/"history.json").write_text(json.dumps(log))
    try:
        if proposal.get("family") not in {"coordinate_affine","coordinate_field"}:
            raise ValueError("Paired coordinate fitting needs a spatial proposal")
        from . import growing_coordinates
        candidate, history = growing_coordinates.acquire(train,check,seed=311)
        report["candidates"] = history
        if candidate is None:
            raise ValueError("No coordinate candidate passed independent examples")
        hidden, readout = candidate
        report["exact"] = [True] * len(check)
        modules=store/"modules"
        modules.mkdir(exist_ok=True)
        if hidden.shape[1]:
            np.savez(run/"weights.npz",coordinate_hidden=hidden,coordinate_readout=readout)
        else:
            report["matrix"]=readout.tolist()
            np.savez(run/"weights.npz",coordinate_affine=readout)
        os.link(run/"weights.npz",modules/f"{name}.npz")
        report["installed"]=True
    finally:
        (run/"decision.json").write_text(json.dumps(report,indent=2))
    return report
