# ось трубы на рисунке: по двум точкам вдоль участка ищутся две кромки (тёмные линии) поперёк, печатается середина и ширина
import sys, numpy as np
from PIL import Image
def seg(im, p, q, hw=30, n=25, wmin=8):
    p=np.array(p,float); q=np.array(q,float); d=(q-p)/np.linalg.norm(q-p); m=np.array([-d[1],d[0]]); C=[]; W=[]
    for t in np.linspace(0,1,n):
        c=p+(q-p)*t; s=np.arange(-hw,hw+.01,.25); X=c[0]+m[0]*s; Y=c[1]+m[1]*s; x0=np.floor(X).astype(int); y0=np.floor(Y).astype(int); fx=X-x0; fy=Y-y0
        ok=(x0>=0)&(y0>=0)&(x0<im.shape[1]-1)&(y0<im.shape[0]-1); v=np.full(len(s),255.); a=im[y0[ok],x0[ok]]; b=im[y0[ok],x0[ok]+1]; e=im[y0[ok]+1,x0[ok]]; f=im[y0[ok]+1,x0[ok]+1]
        v[ok]=a*(1-fx[ok])*(1-fy[ok])+b*fx[ok]*(1-fy[ok])+e*(1-fx[ok])*fy[ok]+f*fx[ok]*fy[ok]
        k=np.where(v<130)[0]
        if not len(k): continue
        g=np.split(k,np.where(np.diff(k)>1)[0]+1); r=[s[u].mean() for u in g]; L=[u for u in r if u<-wmin/2]; U=[u for u in r if u>wmin/2]
        if L and U: C.append(c+m*(max(L)+min(U))/2); W.append(min(U)-max(L))
    C=np.array(C); W=np.array(W); w=np.median(W); k=abs(W-w)<2.0; C=C[k]
    o=C.mean(0); u=np.linalg.svd(C-o)[2][0]; u=u if u@d>0 else -u; r=(C-o)@np.array([-u[1],u[0]])
    return o,u,w,len(C),abs(r).max()
def meet(a,b):
    s=np.linalg.solve(np.array([a[1],-b[1]]).T,b[0]-a[0]); return a[0]+a[1]*s[0]
def load(f): return np.array(Image.open(f).convert("L"),float)
