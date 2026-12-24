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
hit=[]
for y in np.arange(1.470,2.010,0.006):
    for z in np.arange(4.630,4.7455,0.0015):
        for x in np.arange(-0.9330,-0.8995,0.0012):
            p=V((x,y,z))
            if ins(T[0],p) and ins(T[1],p): hit.append((x,y,z,min(T[0].find_nearest(p)[3],T[1].find_nearest(p)[3])))
h=np.array(hit); print("точек внутри обеих",len(h)); 
if len(h): print(h.min(0).round(4),h.max(0).round(4)); print(h[h[:,3].argsort()[::-1][:6]].round(4))
for y0 in np.arange(1.46,2.01,0.03):
    q=h[(h[:,1]>=y0)&(h[:,1]<y0+0.03)]
    if len(q): print("y %.2f"%y0,len(q),"x",q[:,0].min().round(4),q[:,0].max().round(4),"z",q[:,2].min().round(4),q[:,2].max().round(4),"глуб",q[:,3].max().round(4))
