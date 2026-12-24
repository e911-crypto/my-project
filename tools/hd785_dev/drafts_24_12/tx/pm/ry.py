import bpy, os
from mathutils import Vector
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/frame_b12/frame_v3.blend"); bpy.context.view_layer.update(); d=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def hits(p,v):
    L=[]; p=Vector(p); v=Vector(v)
    for _ in range(14):
        ok,q,n,i,o,m=sc.ray_cast(d,p,v,distance=1.0)
        if not ok: break
        L.append((round(q.x,4),o.name.split("@")[1] if "@" in o.name else o.name[:14])); p=q+v*2e-5
    return L
import hd785_frame_dims as FD
z,ys=FD.HP_PLANK; print("планка",z,ys)
for y in ys:
    for dy,dz in ((0,0),(0.012,0),(-0.012,0),(0.02,0.015)): print("z",z+dy,"y",round(y+dz,3),hits((0.45,-(z+dy),y+dz),(1,0,0)))
