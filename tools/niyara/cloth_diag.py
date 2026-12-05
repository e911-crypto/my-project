import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
def ev(ob):
    dg=bpy.context.evaluated_depsgraph_get(); m=ob.evaluated_get(dg).to_mesh(); m.calc_loop_triangles()
    return np.array([v.co[:] for v in m.vertices]), np.array([t.vertices[:] for t in m.loop_triangles]), np.array([v.normal[:] for v in m.vertices])
O=bpy.data.objects
for low,ups in (("cm_reom",["top","jeans","boots","jacket"]),("top",["jeans","jacket"]),("jeans",["jacket"]),("boots",["jeans"])):
    Vv,T,Nn=ev(O[low])
    for u in ups:
        Vu,Tu,_=ev(O[u]); bv=BVHTree.FromPolygons(Vu.tolist(),Tu.tolist()); pts=[]; sds=[]
        for p,nr in zip(Vv,Nn):
            l_,n_,fi,d_=bv.find_nearest(Vector(p),0.03)
            if l_ is None: continue
            dv=np.array(l_)-p; sd=float(dv@nr); tang=np.linalg.norm(dv-sd*nr)
            if tang>0.002+0.15*abs(sd) or sd>=0: continue
            pts.append(p); sds.append(sd)
        if not pts: continue
        pts=np.array(pts); sds=np.array(sds); zb=np.round(pts[:,2]*20)/20
        for z in np.unique(zb):
            m=zb==z; print("%-8s сквозь %-6s высота ~%.2f м: %4d точек, |x| %.2f..%.2f, y %.2f..%.2f, глубина до %.1f мм (медиана %.1f)"%(low,u,z,m.sum(),np.abs(pts[m,0]).min(),np.abs(pts[m,0]).max(),pts[m,1].min(),pts[m,1].max(),-sds[m].min()*1e3,-np.median(sds[m])*1e3))
