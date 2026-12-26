import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in ("l2_body","l2_in"): bpy.ops.import_scene.gltf(filepath=f"out/{f}.glb")
T={}
def tree(n):
    o=bpy.data.objects[n]; me=o.data; me.calc_loop_triangles(); v=[(p.co.x,p.co.z,-p.co.y) for p in me.vertices]; return BVHTree.FromPolygons(v,[t.vertices[:] for t in me.loop_triangles])
d=tree("door_fl"); w=.42; h=.42*ASP if False else .42
import sys; asp=float(sys.argv[1]); h=w*asp
r=[]
for b in (0,.5,1):
    for a in (0,.5,1):
        z=.44-(a-.5)*w; y=.905+(b-.5)*h; hit=d.ray_cast(Vector((2,y,z)),Vector((-1,0,0)))[0]; r.append(hit.x)
print("#",r, "отн. центра",[round(q-r[4],4) for q in r])
s=tree("seat_l")
for z in (.2,.05,-.05,-.15,-.25): print("# подушка z",z,s.ray_cast(Vector((.357,1.15 if z>-.1 else 1.05,z)),Vector((0,-1,0)))[0])
for y in (1.0,1.15,1.3): print("# спинка y",y,s.ray_cast(Vector((.357,y,.2)),Vector((0,0,-1)))[0])
hd=tree("head"); print("# потолок",hd.ray_cast(Vector((.36,1.45,-.13)),Vector((0,1,0)))[0])
