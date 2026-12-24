import bpy,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
with bpy.data.libraries.load(R+"/show/show_v16.blend") as (a,b): b.collections=[c for c in a.collections if c in ("cooling","front_support")]
for c in b.collections: bpy.context.scene.collection.children.link(c)
bpy.context.view_layer.update()
D=bpy.data.objects
for o in list(D):
    if o.type=="MESH" and any(k in o.name for k in ("baffle@561-03-81861","baffle@561-03-81871","baffle@561-03-81832","support@","pedestal@")):
        T=BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]); s=1 if (o.matrix_world@o.data.vertices[0].co).x>0 or "81832" in o.name else -1
        r=[]
        for x in (1.0,1.02,1.04,1.06,1.075):
            for z in np.arange(4.63,4.90,0.01):
                h=T.ray_cast(Vector((s*x,-z,1.340)),Vector((0,0,1)),0.10)
                if h[0] is not None: r.append((x,round(float(z),2),round(h[0].z,3)))
        print(o.name[:40],s,len(r),r[:14])
