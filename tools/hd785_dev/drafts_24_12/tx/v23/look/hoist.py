import bpy,os,collections,numpy as np
from mathutils import Vector
R=os.environ['R']
with bpy.data.libraries.load(R+'/show/show_v22.blend') as (s,d): d.objects=[n for n in s.objects if 'T3130' in n or 'T3120' in n or '561-74-81620' in n]; cols=[c for c in s.collections]
print('коллекции',cols)
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in sorted(d.objects,key=lambda o:o.name):
    b=np.array([(o.matrix_world@Vector(c))[:] for c in o.bound_box]); lo,hi=b.min(0),b.max(0)
    if (lo+hi)[0]<0: continue
    print(o.name[:52],'x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f'%(lo[0],hi[0],lo[2],hi[2],-hi[1],-lo[1]))
