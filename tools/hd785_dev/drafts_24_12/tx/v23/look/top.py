import bpy,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ['R']
with bpy.data.libraries.load(R+'/v23/cut.blend') as (s,d): d.objects=[n for n in s.objects if n.startswith('frame_weldment')]
o=d.objects[0]; bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); M=o.matrix_world
T=BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
for z in (1.906,1.910,1.914):
    print(z,[(round(x,3),round(r[0].z,4) if (r:=T.ray_cast(Vector((x,-z,1.985)),Vector((0,0,-1))))[0] else None) for x in (.598,.602,.606,.61,.62,.65,.70,.74,.755)])
