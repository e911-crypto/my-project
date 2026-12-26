import bpy,sys,re,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.import_scene.gltf(filepath=sys.argv[1])
import collections
for o in bpy.context.scene.objects:
    if o.type!="MESH": continue
    me=o.data; P=np.array([v.co for v in me.vertices]); P=P@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3]
    P=np.c_[P[:,0],P[:,2],-P[:,1]]
    for i,m in enumerate(me.materials):
        vi=np.unique(np.array([v for p in me.polygons if p.material_index==i for v in p.vertices],int))
        if len(vi): Q=P[vi]; print(o.name,m.name,len(vi),Q.min(0).round(2),Q.max(0).round(2))
