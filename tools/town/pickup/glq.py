import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="paz_n.blend"); o=bpy.data.objects["p_Body_.092_Glass_0"]
T=BVHTree.FromPolygons([v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
for y in (1.6,1.8,2.0,2.2,2.4,2.6,2.8):
    r=[]
    for x in (-1.1,-1.0,-0.8,-0.6,-0.4,-0.2,-0.05,0,0.05,0.2,0.4,0.6,0.8,1.0,1.1):
        h=T.ray_cast(Vector((x,-6,y)),Vector((0,1,0))); r.append("  -  " if h[0] is None else "%.3f"%-h[0].y)
    print(y,*r)
for n in ("p_Body_.090_Black_resina_0","p_Plane.181_Black_resina_0"):
    P=np.array([v.co for v in bpy.data.objects[n].data.vertices]); print(n,P.min(0),P.max(0))
for o in bpy.context.scene.objects:
    P=np.array([v.co for v in o.data.vertices])
    if P[:,1].max()<-2.6 and P[:,2].min()>1.5: print(o.name, P.min(0).round(3),P.max(0).round(3))
