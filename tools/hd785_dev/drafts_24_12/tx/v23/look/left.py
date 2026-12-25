import bpy,os,re,numpy as np
from mathutils import Vector
R=os.environ['R']; bpy.ops.wm.open_mainfile(filepath=R+'/v23/upc.blend'); bn={o.name for o in bpy.data.collections['body'].all_objects}
for o in sorted(bpy.data.objects,key=lambda o:o.name):
    if o.type!='MESH' or o.name in bn or o.hide_render: continue
    b=np.array([(o.matrix_world@Vector(c))[:] for c in o.bound_box]); b=np.c_[b[:,0],b[:,2],-b[:,1]]; lo,hi=b.min(0),b.max(0); c=(lo+hi)/2
    if c[2]<1.6 and hi[1]>2.55 and 'T3130' not in o.name and 'tire' not in o.name: print(o.name[:70],o.users_collection[0].name,lo.round(2),hi.round(2))
