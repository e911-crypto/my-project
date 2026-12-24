import bpy,os,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
R=os.environ["R"]
with bpy.data.libraries.load(R+"/frame_b13/frame_v3.blend") as (a,b): b.objects=[n for n in a.objects if n.startswith("frame_v3")]
o=max((q for q in b.objects if q.type=="MESH"),key=lambda q:len(q.data.vertices)); T=BVHTree.FromPolygons([o.matrix_basis@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
m=lambda x,y,z:V((x,-z,y))
print("ИТОГ наружная грань |x|, мм (столбцы z, строки y)"); Z=np.arange(2.93,3.16,0.02); print("ИТОГ       "+" ".join("%5.2f"%z for z in Z))
for y in np.arange(2.13,1.86,-0.02):
    r=[]
    for z in Z:
        h=T.ray_cast(m(1.3,y,z),V((-1,0,0))); r.append("%5.0f"%(h[0].x*1e3) if h[0] else "  -  ")
    print("ИТОГ y%.2f "%y+" ".join(r))
print("ИТОГ задняя грань рамы у шланга (z), столбцы x"); X=[-1.20,-1.21,-1.22,-1.23,-1.24,-1.25,-1.28]; print("ИТОГ       "+" ".join("%6.2f"%x for x in X))
for y in np.arange(1.50,1.12,-0.02):
    r=[]
    for x in X:
        h=T.ray_cast(m(x,y,4.30),V((0,-1,0))); r.append("%6.3f"%(-h[0].y) if h[0] else "   -  ")
    print("ИТОГ y%.2f "%y+" ".join(r))
