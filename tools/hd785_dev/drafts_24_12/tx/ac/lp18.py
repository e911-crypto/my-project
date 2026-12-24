import bpy,os,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import hd785_hyd_accum as A
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/ac/ac1.blend"); bpy.context.view_layer.update()
with bpy.data.libraries.load(R+"/frame_b18/frame_v3.blend") as (a,b): b.objects=["frame_v3"]
bpy.context.scene.collection.objects.link(b.objects[0]); bpy.context.view_layer.update()
def tr(o): return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
F=tr(bpy.data.objects["frame_v3"])
for sx,pn in ((1,"561-43-8B310"),(-1,"561-43-8B910")):
    o=[o for o in bpy.data.objects if o.name.startswith("bracket@"+pn)][0]; B=tr(o); e=A.ORG[sx]
    out=lambda u,w,y: Vector((sx*(e[0]+A.SY*u+A.CY*w),-(e[1]+A.CY*u-A.SY*w),y+A.DY))
    n=(out(0,1,0)-out(0,0,0)).normalized()
    # луч снаружи внутрь: что раньше — лист или рама
    bad=[]
    for y in np.arange(1.22,2.32,0.01):
        for u in np.arange(-0.44,0.03,0.01):
            q=out(u,0.0,y)+n*0.004   # точка в 4 мм над наружной гранью листа
            h=B.ray_cast(q,-n,0.012)
            if h[0] is None: continue
            f=F.ray_cast(q+n*0.3,-n,0.32)
            if f[0] is not None and (f[0]-h[0]).dot(n)>0.0003: bad.append((u,y,(f[0]-h[0]).dot(n)*1000))
    b=np.array(bad)
    print("ЛИСТ",pn,"точек рамы перед листом",len(bad), "" if not len(bad) else "u %.3f…%.3f y %.3f…%.3f, наибольший выход %.1f мм"%(b[:,0].min(),b[:,0].max(),b[:,1].min(),b[:,1].max(),b[:,2].max()))
    if len(bad):
        for y in sorted(set(np.round(b[:,1],3))): 
            s=b[np.abs(b[:,1]-y)<.001]; print("  y %.2f"%y," ".join("%.2f:%.0f"%(t[0],t[2]) for t in s))
