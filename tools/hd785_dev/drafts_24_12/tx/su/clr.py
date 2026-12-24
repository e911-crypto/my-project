# зазоры огибающей линии до деталей: python3 clr.py <порог мм> npz ... [-x regex]
import bpy, sys, re, numpy as np
import hd785_hyd_suction as H
a=sys.argv[2:]; sk=None
if "-x" in a: i=a.index("-x"); sk=re.compile(a[i+1]); a=a[:i]
lim=float(sys.argv[1])/1e3; G=H.paths()
P=np.vstack([G[k] for k in ("main","branch","t160","elbow","hose")]); print("длины, мм:",{k:round(1e3*np.linalg.norm(np.diff(G[k],axis=0),axis=1).sum()) for k in ("main","branch","stub","t160","elbow","hose")})
lo,hi=P.min(0)-0.12,P.max(0)+0.12; res={}
for f in a:
    z=np.load(f); t=z["tri"]; t=np.stack([t[...,0],-t[...,2],t[...,1]],-1); ix=z["idx"]; nm=z["names"]; co=z["colls"]
    k=((t.max(1)>lo)&(t.min(1)<hi)).all(1); t,ix=t[k],ix[k]; c=t.mean(1); r=np.linalg.norm(t-c[:,None],axis=2).max(1)
    d=np.concatenate([H.env_world(c[i:i+200000]) for i in range(0,len(c),200000)]); k=d<r+lim; t,ix,r=t[k],ix[k],r[k]
    pts=[];pi=[]
    for q,i,rr in zip(t,ix,r):
        n=max(1,min(60,int(np.ceil(rr/0.004)))); u=[(x/n,y/n) for x in range(n+1) for y in range(n+1-x)]; u=np.array(u); pts.append(q[0]+u[:,:1]*(q[1]-q[0])+u[:,1:]*(q[2]-q[0])); pi.append(np.full(len(u),i))
    if not pts: continue
    pts=np.vstack(pts); pi=np.concatenate(pi); d=np.concatenate([H.env_world(pts[i:i+200000]) for i in range(0,len(pts),200000)])
    for i in np.unique(pi):
        m=pi==i; j=np.argmin(np.where(m,d,9)); 
        if d[j]<lim: res[(co[i],nm[i])]=(d[j]*1e3,pts[j],int((m&(d<0)).sum()))
for (c,n),(d,p,m) in sorted(res.items(),key=lambda t:t[1][0]):
    if sk and sk.search(n): continue
    print("%7.1f %5d  %-26s %-46s X %.3f Y %.3f Z %.3f"%(d,m,c[:26],n[:46],*p))
