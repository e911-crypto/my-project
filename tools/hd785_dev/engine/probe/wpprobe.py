import bpy, os, numpy as np
import hd785_waterpump as W
from scipy import ndimage as ND
R=os.environ["R"]; Z=np.load(R+"/n8/new/wpzone.npz")
Fs={"корпус1":(W.body_field,(-72,-121,-132),(102,203,W.C_TOP+2)),"корпус12":(W.housing_field,(98,-121,-130),(248,190,126)),"колено36":(W.conn36_field,(98,W.B_OC-2,-92),(368,202,179)),"корпус23":(W.conn23_field,(-28,98,W.C_TOP-30),(104,219,W.C_PAD+2))}
print("C_P32 %.1f C_TOP %.1f C_PAD %.1f B_WALL %.1f RIM %.1f %.1f"%(W.C_P32,W.C_TOP,W.C_PAD,W.B_WALL,W.RIM_B,W.RIM_C))
for n,(f,lo,hi) in Fs.items():
    h=3.0; ax=[np.arange(l,u,h) for l,u in zip(lo,hi)]; G=np.stack(np.meshgrid(*ax,indexing="ij"),-1); sh=G.shape[:3]; d=f(G.reshape(-1,3)).reshape(sh)
    m=d<0; lb,k=ND.label(m); sz=ND.sum(m,lb,range(1,k+1))*h**3/1e6; p=G[m]; print(n,"объём %.2f дм³ (%.1f кг)"%(m.sum()*h**3/1e6,m.sum()*h**3/1e6*7.2),"тел",k,np.round(sorted(sz)[::-1][:4],3),"габарит",p.min(0).round(),p.max(0).round())
    r=[]
    for key in Z.files:
        q=Z[key]; q=q[np.all((q>lo)&(q<hi),1)]
        if len(q):
            v=f(q.astype(float)); i=int(v.argmin())
            if v[i]<1.0: r.append((v[i],key,q[i].round()))
    for v,key,q in sorted(r,key=lambda t:t[0])[:14]: print("   %6.1f"%v,key[:52],q)
