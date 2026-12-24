import os
import numpy as np,cv2
U=[0.3,2,4,6.5,9.5,13,18]; NX,NY=49,25; F=96; O=[]; kz=cv2.imread(os.environ['S']+'/merge/game/assets/flags/kz.png'); kz=cv2.resize(kz,(960,480),interpolation=3)
def shot(P,im):
    W,H=300,260; out=np.full((H,W,3),(235,215,190),'f4'); zb=np.full((H,W),-1e9); s=92; q=P.reshape(NY,NX,3); du=np.gradient(q,axis=1); dv=np.gradient(q,axis=0); n=np.cross(dv,du); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; L=np.array([.35,.6,.72]); sh=.35+.65*np.abs(n@L)
    up=lambda a: cv2.resize(a.astype('f4'),(NX*14,NY*14),interpolation=1)
    X,Y,Z,Sh=up(q[...,0]),up(q[...,1]),up(q[...,2]),up(sh); px=(X*s*.92+Z*s*.38+25).astype(int); py=(-Y*s+20).astype(int); d=Z*.92-X*.38; tx=np.linspace(0,959,NX*14).astype(int); ty=np.linspace(0,479,NY*14).astype(int); C=im[ty][:,tx]*Sh[...,None]
    o=np.argsort(d.ravel()); px,py,C=px.ravel()[o],py.ravel()[o],C.reshape(-1,3)[o]; k=(px>=0)&(px<W)&(py>=0)&(py<H); out[py[k],px[k]]=C[k]; cv2.line(out,(20,8),(20,H),(120,120,120),4); return out
rows=[]
for u in U:
    P=np.fromfile(f'w{u}.bin','<f4').reshape(-1,NY*NX,3); n=len(P); print(u,n,'x',P[...,0].min().round(2),P[...,0].max().round(2),'y',P[...,1].min().round(2),P[...,1].max().round(2),'z',np.abs(P[...,2]).max().round(2),'шаг кадра макс',np.abs(np.diff(P,axis=0)).max().round(2))
    B=24; Q=P[:F].copy(); 
    for i in range(B): t=i/B; t=t*t*(3-2*t); Q[i]=P[F+i]*(1-t)+P[i]*t
    O.append(Q); rows.append(np.hstack([shot(Q[f],kz) for f in (30,42,54,66,78)]))
A=np.concatenate(O); T=np.zeros(A.shape[:2]+(4,),'<f2'); T[...,:3]=A; T.tofile(os.environ['S']+'/merge/game/assets/flags/cloth.bin'); print(T.shape,T.nbytes)
cv2.imwrite('chk.jpg',np.hstack([np.vstack(rows[:4]),np.vstack(rows[4:]+[rows[0]*0])]))
