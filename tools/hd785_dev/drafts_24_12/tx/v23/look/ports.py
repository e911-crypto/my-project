import bpy,os,re,numpy as np
from mathutils import Vector
R=os.environ['R']
with bpy.data.libraries.load(R+'/show/show_v22.blend') as (s,d): d.objects=[n for n in s.objects if re.search(r'@(H0100-0110(07|10|02|29)|H3410-036007)',n) and re.search(r'33|371-31465|block|702-21|body|bracket|561-60-81141|07372',n)]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in sorted(d.objects,key=lambda o:o.name):
    b=np.array([(o.matrix_world@Vector(c))[:] for c in o.bound_box]); lo,hi=b.min(0),b.max(0)
    if re.search('31465|block|702-21-02|valve|81141|body|bracket',o.name): print(o.name[:56],'x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f'%(lo[0],hi[0],lo[2],hi[2],-hi[1],-lo[1]))
