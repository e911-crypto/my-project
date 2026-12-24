# грань рамы b15 снаружи в местах болтов аккумуляторов (z, y) по обоим бортам
import bpy,os,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
import hd785_hyd_accum as A, hd785_ext_lib as X
R=os.environ["R"]
with bpy.data.libraries.load(R+"/frame_b15/frame_v3b.blend") as (a,b): b.objects=list(a.objects)
T=[]
for o in b.objects:
    me=o.data; me.calc_loop_triangles(); T.append((o.name,BVHTree.FromPolygons([o.matrix_basis@v.co for v in me.vertices],[t.vertices[:] for t in me.loop_triangles])))
def hit(sx,z,y):
    best=None
    for n,t in T:
        q=t.ray_cast(V((sx*1.6,-z,y)),V((-sx,0,0)))
        if q[0] is not None and (best is None or q[3]<best[0]): best=(q[3],q[0].x,n[:26],q[1])
    return "нет" if best is None else "%.3f %s n(%.2f %.2f %.2f)"%(best[1],best[2],best[3].x,best[3].z,-best[3].y)
for sx in (-1,1):
    for y in A.Y_RB: print("ИТОГ зад sx",sx,"z",A.Z_RB,"y",y,hit(sx,A.Z_RB,y))
    for yc in A.Y_WING[sx]:
        for s in (-1,1): print("ИТОГ перед sx",sx,"z %.3f y %.3f"%(A.U1+0.042,yc+s*0.027),hit(sx,A.U1+0.042,yc+s*0.027))
    # карта |x| наружной грани
    zs=np.arange(2.1,3.01,0.1); print("ИТОГ карта sx",sx,"z:",np.round(zs,1))
    for y in np.arange(2.3,1.19,-0.1): print("ИТОГ y %.1f"%y," ".join((lambda h:h[:7] if h!="нет" else "  -   ")(hit(sx,z,y)) for z in zs))
