"""Слои рамы вдоль луча изометрии в проекции рис. 346 (окно u0 u1 v0 v1, крат k); 4 процесса. lay2.py имя u0 u1 v0 v1 k [список имён деталей через запятую]"""
import bpy,os,sys,numpy as np,cv2
from multiprocessing import Pool
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,'tools/hd785_dev/frame'); import isofit as I
S,R=os.environ['S'],os.environ['R']; nm=sys.argv[1]; u0,u1,v0,v1,k=map(int,sys.argv[2:7]); pat=sys.argv[7].split(',') if len(sys.argv)>7 else ['frame_weldment']
w=(1.77981417,-186.66367572,-469.59601182); d=Vector((-1,-1,-1)).normalized(); W,H=(u1-u0)*k,(v1-v0)*k; NL=4
Z=np.load(R+'/tx/fnd/near.npz'); names=[str(n) for n in Z['names']]; V=[];F=[];n=0
xs,ys=((np.array([u0,u1])-w[1])/w[0]),((np.array([v0,v1])-w[2])/w[0])
for i,q in enumerate(names):
    if not any(p in q for p in pat): continue
    v,t=Z['v%d'%i],Z['t%d'%i]; uv=np.asarray(I.proj(v)); a,b=uv[t].min(1),uv[t].max(1); ok=(b[:,0]>xs[0]-1)&(a[:,0]<xs[1]+1)&(b[:,1]>ys[0]-1)&(a[:,1]<ys[1]+1); t=t[ok]; idx,inv=np.unique(t,return_inverse=True); V+=v[idx].tolist(); F+=(inv.reshape(-1,3)+n).tolist(); n+=len(idx)
T=BVHTree.FromPolygons(V,F)
def row(j):
    L=np.full((NL,W,3),255,np.uint8); P=np.full((NL,W,3),np.nan,np.float32)
    for i in range(W):
        u=u0+(i+.5)/k-.5; v=v0+(j+.5)/k-.5; s=Vector(I.solve(((u-w[1])/w[0],(v-w[2])/w[0]),z=4.2)); m=0
        for _ in range(12):
            h=T.ray_cast(s,d)
            if h[0] is None or m>=NL: break
            c=h[1]
            if c.dot(d)<0: L[m,i]=(90+150*abs(c.z),90+150*abs(c.y),90+150*abs(c.x)); P[m,i]=h[0]; m+=1
            s=h[0]+d*1e-4
    return L,P
if __name__=='__main__':
    with Pool(4) as p: r=p.map(row,range(H),8)
    L=np.stack([a for a,_ in r],1); P=np.stack([b for _,b in r],1); fig=cv2.imread(S+'/cat/fig_346.png',0); g=cv2.resize(fig[v0:v1,u0:u1],(W,H),interpolation=cv2.INTER_CUBIC)<128
    for m in range(NL): L[m][g]=0
    cv2.imwrite(S+'/cat/%s.png'%nm,np.vstack([np.hstack([L[0],L[1]]),np.hstack([L[2],L[3]])])); np.save(S+'/cat/%s.npy'%nm,P); print(len(F),'граней')
