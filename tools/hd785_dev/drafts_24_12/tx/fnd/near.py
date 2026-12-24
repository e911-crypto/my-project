# соседи из v19 по габариту зоны крыльев → near.blend (без деталей, которые заменяются)
import bpy,os,re
import numpy as np
from mathutils import Vector
R=os.environ['R']
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
with bpy.data.libraries.load(R+"/show/show_v19.blend") as (a,b): b.objects=[n for n in a.objects if not re.search('@M3210|@J3210-009001|D0100-020|H0100-016|@T3|@(P|N|S)\\d|@A\\d|@K0200',n)]
C=bpy.data.collections.new('near'); bpy.context.scene.collection.children.link(C); T=[]
for o in b.objects:
    if o is not None and o.type=='MESH' and len(o.data.polygons): C.objects.link(o); T.append(o)
bpy.context.view_layer.update(); k=0
for o in T:
    q=np.array([(o.matrix_world@Vector(c))[:] for c in o.bound_box]); q=np.c_[q[:,0],q[:,2],-q[:,1]]; lo,hi=q.min(0),q.max(0)
    ax=abs(lo[0])>.95 or abs(hi[0])>.95
    if not(ax and hi[1]>.8 and lo[1]<3.6 and hi[2]>.8 and lo[2]<2.4) or o.get('hide') is True: C.objects.unlink(o)
    else: k+=1
print('соседей',k,'из',len(T)); bpy.data.batch_remove([o for o in bpy.data.objects if not o.users_collection])
bpy.data.batch_remove([m for m in bpy.data.meshes if not m.users]); bpy.ops.wm.save_as_mainfile(filepath=R+'/tx/fnd/near.blend',compress=False)
