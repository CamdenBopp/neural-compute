"""Fit a normalized coordinate field from paired images; add learned hinge units as needed."""
import numpy as np
from .visual_evidence import grid


def matches(pairs):
    X,Y=[],[]
    for src,dst in pairs:
        def keys(im):
            return im.astype(np.int64).reshape(-1,3) @ [65536,256,1]
        colors,first,counts=np.unique(keys(src),return_index=True,return_counts=True)
        colors,first=colors[counts==1],first[counts==1]
        if not len(colors):
            continue
        target=keys(dst)
        i=np.searchsorted(colors,target).clip(0,len(colors)-1)
        valid=colors[i]==target
        g=grid(src.shape).reshape(-1,3)
        X.append(g[valid])
        Y.append(g[first[i[valid]],:2])
    if not X or sum(map(len,X))<3:
        raise ValueError("Insufficient unique source colors")
    return np.concatenate(X),np.concatenate(Y)


def design(x,h):
    return np.column_stack((x,np.maximum(x@h,0)))


def fit(x,y,width,rng):
    # Variable projection: solve the readout exactly at each candidate set of
    # hidden weights, then move the hinge locations using a damped linearization.
    h=rng.normal(size=(3,width))
    if width:
        h[2]=-np.sum(h[:2]*rng.uniform(.2,.8,size=(2,width)),axis=0)
    for _ in range(45):
        z=design(x,h)
        read=np.linalg.lstsq(z,y,rcond=1e-10)[0]
        residual=y-z@read
        mse=np.mean(residual**2)
        if width==0 or mse<1e-17:
            break
        deriv=np.einsum("na,nh,hc->ncah",x,(x@h)>0,read[3:]).reshape(len(x),-1)
        deriv-=z@np.linalg.lstsq(z,deriv,rcond=1e-10)[0]
        jac=deriv.reshape(2*len(x),3*width)
        step=np.linalg.lstsq(jac,residual.ravel(),rcond=1e-8)[0].reshape(3,width)
        for scale in (1,.5,.25,.125,.0625,.03125):
            candidate=h+scale*step
            nz=design(x,candidate)
            nr=y-nz@np.linalg.lstsq(nz,y,rcond=1e-10)[0]
            if np.mean(nr**2)<mse*(1-1e-10):
                h=candidate
                break
        else:
            break
    z=design(x,h)
    read=np.linalg.lstsq(z,y,rcond=1e-10)[0]
    return h,read,float(np.mean((z@read-y)**2))


def apply(im,h,read):
    height,width=im.shape[:2]
    coords=design(grid(im.shape).reshape(-1,3),h)@read
    x,y=np.rint(coords*[width-1,height-1]).astype(int).T
    return im[y.clip(0,height-1),x.clip(0,width-1)].reshape(im.shape)


def acquire(train,verify,seed):
    x,y=matches(train)
    rng=np.random.default_rng(seed)
    history=[]
    for width in (0,1,2,4):
        candidates=[fit(x,y,width,rng) for _ in range(3 if width else 1)]
        h,read,error=min(candidates,key=lambda c:c[2])
        exact=sum(np.array_equal(apply(a,h,read),b) for a,b in verify)
        history.append(dict(width=width,fit_mse=error,verified=exact))
        if exact==len(verify):
            return (h,read),history
    return None,history
