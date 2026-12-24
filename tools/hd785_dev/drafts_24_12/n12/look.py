import bpy, sys
from mathutils import Vector
R="/tmp/claude-0/s/980377828174/scratchpad/w520"
with bpy.data.libraries.load(R+"/n12/housing.blend") as (a,b): b.objects=[o for o in a.objects if o.startswith("fwh_housing@")]
o=b.objects[0]; print(o.name, len(o.data.vertices))
from mathutils.bvhtree import BVHTree
t=BVHTree.FromPolygons([v.co[:] for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
for y,z in ((180,-366.5),(94,-366.5),(29,-366),(-146,-366)):
    for dz in (0,-10,10,-20,20):
        p=Vector((.4,-(z+dz)/1000,y/1000)); out=[]; d=Vector((1,0,0)); x=p.copy()
        for _ in range(6):
            h=t.ray_cast(x,d)
            if h[0] is None: break
            out.append(round(h[0].x*1000,1)); x=h[0]+d*1e-5
        print(y,z+dz,out)
