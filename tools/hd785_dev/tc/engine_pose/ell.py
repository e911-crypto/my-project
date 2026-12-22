"""Подбор эллипса: полуось rx вдоль строки и ry вдоль столбца по точкам линии на лучах из центра."""
import numpy as np
from PIL import Image
_c={}
def L(f,th=128):
    if f not in _c: _c[f]=np.array(Image.open(f).convert('L'))<th
    return _c[f]
def ell(f,cx,cy,r,dr=6,n=360,it=6,show=None,tilt=False):
    b=L(f); rx=ry=r; phi=0
    for k in range(it):
        P=[]
        for t in np.arange(n)*2*np.pi/n:
            c,s=np.cos(t),np.sin(t)
            rad=np.arange(-dr,dr+.01,0.25)
            X=cx+(rx+rad)*c; Y=cy+(ry+rad)*s
            i=np.round(Y).astype(int); j=np.round(X).astype(int)
            ok=(i>=0)&(j>=0)&(i<b.shape[0])&(j<b.shape[1])
            v=np.zeros(len(rad),bool); v[ok]=b[i[ok],j[ok]]
            if v.any() and v.sum()<4*5:
                q=rad[v].mean(); P.append((cx+(rx+q)*c,cy+(ry+q)*s))
        P=np.array(P)
        if len(P)<20: return None
        x,y=P[:,0]-cx,P[:,1]-cy
        A=np.c_[x*x,y*y,x,y]+0; w=np.ones(len(P))
        for _ in range(8):
            sol,*_r=np.linalg.lstsq(A*w[:,None],w,rcond=None); e=A@sol-1; s0=np.median(np.abs(e))+1e-6; w=1/(1+(e/(2*s0))**2)
        a_,b_,c_,d_=sol; x0=-c_/(2*a_); y0=-d_/(2*b_); g=1+c_*c_/(4*a_)+d_*d_/(4*b_)
        cx+=x0; cy+=y0; rx=np.sqrt(g/a_); ry=np.sqrt(g/b_); dr=max(3,dr*0.8)
    e=A@sol-1; return dict(cx=round(cx,2),cy=round(cy,2),rx=round(rx,2),ry=round(ry,2),k=round(ry/rx,4),n=len(P),sd=round(float(np.median(np.abs(e)))*r/2,2))
