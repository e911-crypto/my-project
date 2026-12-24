import bpy,os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
def tr(f,sel):
    with bpy.data.libraries.load(f) as (a,b): b.objects=[n for n in a.objects if sel(n)]
    for o in b.objects: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update(); return b.objects
A=[(o,BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])) for o in tr(R+"/frame_b17/frame_v3.blend",lambda n:True) if o.type=="MESH"]
for x,z in ((-.107,2.84),(.104,2.84),(0,2.84),(.2,2.84),(.3,2.9),(0,2.75),(0,3.0),(-.231,2.647),(-.231,2.74)):
    r=[]
    for o,t in A:
        p=Vector((x,-z,1.7)); 
        for k in range(12):
            h=t.ray_cast(p,Vector((0,0,-1)),1.2)
            if h[0] is None: break
            r.append((round(h[0].z,4),o.name)); p=h[0]-Vector((0,0,1e-5))
    print("Л x %.3f z %.3f:"%(x,z),sorted(r,reverse=True)[:8])
