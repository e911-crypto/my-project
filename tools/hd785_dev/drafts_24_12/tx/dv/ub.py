# какая оболочка рамы у боковой скобы и где край листа у конца шланга перелива; размеры втулок
import bpy,os,numpy as np
R=os.environ["R"]
with bpy.data.libraries.load(R+"/frame_b13/frame_v3.blend") as (a,b): b.objects=[n for n in a.objects if n.startswith("frame_v3") or n.startswith("frame_weldment")]
with bpy.data.libraries.load(R+"/tx/pm/bush.blend") as (a,c): c.objects=[n for n in a.objects if n.startswith("bushing")]
o=max((q for q in b.objects if q.type=="MESH"),key=lambda q:len(q.data.vertices)); print("РАМА",o.name,len(o.data.vertices))
n=len(o.data.vertices); v=np.empty(n*3); o.data.vertices.foreach_get("co",v); v=v.reshape(-1,3); M=np.array(o.matrix_basis); v=v@M[:3,:3].T+M[:3,3]; W=np.stack([v[:,0],v[:,2],-v[:,1]],1)
import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
e=np.empty(len(o.data.edges)*2,int); o.data.edges.foreach_get("vertices",e); e=e.reshape(-1,2); k,l=cc(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)),False)
def near(p,r,tag):
    d=np.linalg.norm(W-np.array(p),axis=1); 
    order=[]
    for i in np.argsort(d)[:4000]:
        if l[i] not in order: order.append(l[i])
        if len(order)==5 or d[i]>r: break
    for j in order: m=l==j; print("ИТОГ",tag,"оболочка",j,"вершин",m.sum(),"до точки %.1f мм"%(d[m].min()*1e3),"x y z",W[m].min(0).round(3),W[m].max(0).round(3))
near((0.875,2.030,2.957),0.05,"скоба"); near((-1.224,1.339,4.668),0.06,"шланг")
for q in c.objects:
    P=np.array([(q.matrix_basis@x.co)[:] for x in q.data.vertices]); ax=int(np.argmin(np.ptp(P,0))) ; print("ИТОГ втулка",q.name[:46],P.min(0).round(4),P.max(0).round(4),"масса",round(q.get("mass",0),3))
