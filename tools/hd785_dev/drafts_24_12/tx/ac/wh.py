import bpy,sys,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
fr=bpy.data.objects["frame_v3"]; M=fr.matrix_world
fv=[M@v.co for v in fr.data.vertices]; T=BVHTree.FromPolygons(fv,[p.vertices[:] for p in fr.data.polygons])
def cnt(p,d):
    n=0; q=p.copy(); d=Vector(d).normalized()
    for _ in range(60):
        h=T.ray_cast(q,d)
        if h[0] is None: break
        n+= 1 if h[1].dot(d)>0 else -1; q=h[0]+d*1e-5
    return n
for nm in sys.argv[2:]:
    o=bpy.data.objects[nm]; r=[]
    for v in o.data.vertices:
        p=o.matrix_world@v.co; h=T.find_nearest(p)
        if h[3]<0.03 and sum(cnt(p,d)>0 for d in ((.31,.52,.79),(-.61,.33,.72),(.2,-.9,.35)))>=2: r.append((h[3],p,h[0],h[1]))
    r.sort(key=lambda q:-q[0]); P=np.array([q[1][:] for q in r]) if r else np.zeros((0,3)); print(nm,len(r))
    if len(r): print("  |x| %.3f…%.3f  z %.3f…%.3f  y %.3f…%.3f"%(abs(P[:,0]).min(),abs(P[:,0]).max(),(-P[:,1]).min(),(-P[:,1]).max(),P[:,2].min(),P[:,2].max()))
    for q in r[::max(1,len(r)//10)]: print("  %.2f мм  точка |x| %.4f z %.4f y %.4f  ближ. грань |x| %.4f z %.4f y %.4f  норм (%.2f %.2f %.2f)"%(q[0]*1000,abs(q[1].x),-q[1].y,q[1].z,abs(q[2].x),-q[2].y,q[2].z,q[3].x,-q[3].y,q[3].z))
