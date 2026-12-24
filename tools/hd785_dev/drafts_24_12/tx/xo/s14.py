# сечение щитка 81871 и стенки опоры горизонтальной плоскостью: где тело щитка внутри тела опоры (сетка точек, лучи)
import bpy, os, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/xo/fr19.blend") as (a,b): b.objects=["baffle@561-03-81871@C0110-019004","support@561-03-81131@C0110-019001"]
T=[]
for o in b.objects:
    v=[V((q.co.x,q.co.z,-q.co.y)) for q in o.data.vertices]; T.append(BVHTree.FromPolygons(v,[tuple(p.vertices) for p in o.data.polygons]))
D=V((0.5313,0.3127,0.7873)).normalized()
def ins(t,p):
    n=0; q=p.copy()
    for _ in range(60):
        h=t.ray_cast(q,D)
        if h[0] is None: break
        n+= 1 if h[1].dot(D)>0 else -1; q=h[0]+D*1e-6
    return n>0
o=b.objects[1]; v=np.array([(q.co.x,q.co.z,-q.co.y) for q in o.data.vertices])
m=(v[:,0]<-0.9290)&(v[:,1]>1.40)&(v[:,1]<2.02)
u=np.unique(v[m].round(4),axis=0); print("вершин опоры снаружи стенки",len(u)); print(u[:: max(1,len(u)//24)])
for p in (V((-0.9318,1.86,4.6915)),V((-0.9318,1.74,4.660)),V((-0.9318,1.55,4.6915))):
    for t,n in zip(T,("щиток","опора")):
        for d in (V((-1,0,0)),V((1,0,0)),V((0,0,1)),V((0,1,0))):
            q=p.copy(); s=[]
            for _ in range(12):
                r=t.ray_cast(q,d)
                if r[0] is None: break
                s.append("%+d@%.4f"%(1 if r[1].dot(d)>0 else -1,(r[0]-p).length)); q=r[0]+d*1e-6
            print(n,[round(c,3) for c in p],tuple(int(c) for c in d),s[:8])
