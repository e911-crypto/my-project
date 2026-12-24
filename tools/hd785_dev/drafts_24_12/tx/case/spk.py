import bpy, os, numpy as np, hd785_tx_case as C
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/case/unit.blend") as (s,d): d.meshes=[m for m in s.meshes if m.startswith("tx_case")]
me=d.meshes[0]; n=len(me.vertices); X=np.empty(n*3,np.float32); me.vertices.foreach_get("co",X); X=X.reshape(-1,3)*1e3; P=np.stack([X[:,0],X[:,2],-X[:,1]],1).astype(float)
F=np.empty(len(me.loops),np.int32); me.loops.foreach_get("vertex_index",F); F=F.reshape(-1,3); N=np.empty(len(F)*9,np.float32); me.corner_normals.foreach_get("vector",N); N=N.reshape(-1,3,3); N=np.stack([N[:,:,0],N[:,:,2],-N[:,:,1]],2)
c=P[F].mean(1); z=(c[:,0]>380)&(c[:,0]<560)&(c[:,1]>-338)&(c[:,1]<-215)&(c[:,2]>0); w=(40.2-.7255*c[:,1])/.688; z&=c[:,2]>w-3; print("граней",z.sum())
T=np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]],float)
def grad(Q):
    g=np.zeros((len(Q),3))
    for t in T: g+=C.case_field(Q+t*.05)[:,None]*t
    return g/np.linalg.norm(g,axis=1)[:,None]
Fz=F[z]; Nz=N[z]; cz=c[z]; A=P[Fz]; cr=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]); ar=np.linalg.norm(cr,axis=1)/2; fn=cr/np.maximum(2*ar,1e-9)[:,None]
g=grad(cz); fc=C.case_field(cz); ang=lambda a,b:np.degrees(np.arccos(np.clip((a*b).sum(-1),-1,1)))
ni=Nz.mean(1); ni/=np.linalg.norm(ni,axis=1)[:,None]; e=ang(ni,g); fe=ang(fn,g); gv=grad(A.reshape(-1,3)).reshape(-1,3,3); ev=ang(Nz,gv); L=np.linalg.norm(A-np.roll(A,1,1),axis=2).max(1)
print("ошибка нормали в середине: площадь >2° %.1f%% >5° %.1f%% >15° %.1f%%"%tuple(100*ar[e>q].sum()/ar.sum() for q in (2,5,15)),"| грань/поле >5° %.1f%%"%(100*ar[fe>5].sum()/ar.sum()),"| углы не по полю >2°: %.1f%%"%(100*(ev>2).mean()),"|поле в середине| p95 max",np.percentile(np.abs(fc),95).round(3),np.abs(fc).max().round(3))
okf=np.abs(fc)<.45; print("литьё: площадь >2° %.1f%% >5° %.1f%%"%tuple(100*ar[(e>q)&okf].sum()/ar[okf].sum() for q in (2,5)),"углы не по полю >2° %.1f%%"%(100*(ev[okf]>2).mean())); i=np.argsort(-(e*ar*okf))[:16]
for k in i: print("пл %.1f мм² длина %.1f ош %.1f° грань/поле %.1f° поле %.3f u,v,w %s углы к полю %s разброс нормалей углов %s"%(ar[k],L[k],e[k],fe[k],fc[k],cz[k].round(1),ev[k].round(1),ang(Nz[k],np.roll(Nz[k],1,0)).round(1)))
