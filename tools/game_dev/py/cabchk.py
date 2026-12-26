"""Проводка плана против предметов отделки: python3 cabchk.py <выгрузка zz_cabchk> <items.pkl> <модуль>. Точка трассы внутри рамки предмета и касание его граней."""
import sys, struct, pickle, numpy as np
from scipy.spatial import cKDTree
b=open(sys.argv[1],"rb").read(); o=0; S=[]; J=[]
while o<len(b):
    n=struct.unpack_from("<I",b,o)[0]; nm=b[o+4:o+4+n].decode(); o+=4+n; v,k=struct.unpack_from("<II",b,o); o+=8
    V=np.frombuffer(b,np.float32,v*3,o).reshape(-1,3); o+=v*12; I=np.frombuffer(b,np.int32,k,o).reshape(-1,3); o+=k*4
    (S if nm.startswith("shop/") else J).append((nm,V,I))
def dense(L,st):
    out=[]
    for nm,V,I in L:
        t=V[I]; a=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2; n=np.clip((a/st**2).astype(int)+1,1,4000); r=np.repeat(np.arange(len(t)),n); u=np.random.RandomState(1).rand(len(r),2); s=u.sum(1)>1; u[s]=1-u[s]; q=t[r]; out.append(q[:,0]+(q[:,1]-q[:,0])*u[:,:1]+(q[:,2]-q[:,0])*u[:,1:])
    return np.concatenate(out)
P=dense(J,0.012); lo,hi=P.min(0)-.1,P.max(0)+.1
L=[]
for nm,V,I in S:
    t=V[I]; k=np.all((t.max(1)>=lo)&(t.min(1)<=hi),1); L.append((nm,V,I[k]))
Q=dense([x for x in L if len(x[2])],0.012); d,_=cKDTree(Q).query(P,workers=3,distance_upper_bound=.05)
items=pickle.load(open(sys.argv[2],"rb"))[sys.argv[3]]; own=[]
near=P[d<0.007]; print("точек трасс",len(P),"ближе 7 мм к отделке",len(near))
seen={}
for it in items:
    if it["kind"]=="arch": continue
    k=np.all((near>it["lo"]-.004)&(near<it["hi"]+.004),1)
    if k.sum()>2: q=near[k]; print("  %-44s точек %5d  x %.2f…%.2f y %.2f…%.2f z %.2f…%.2f"%(it["name"][:44],k.sum(),*sum(([q[:,i].min(),q[:,i].max()] for i in range(3)),[])))
