import bpy,os,re,numpy as np
from mathutils import Vector
R=os.environ['R']; bpy.ops.wm.open_mainfile(filepath=R+'/show/show_v22.blend')
P=[('шток низ',(1.03,1.01,-.43)),('блок гильзы',(1.03,1.30,-.13))]
for o in bpy.data.objects:
    if o.type!='MESH': continue
    b=np.array([(o.matrix_world@Vector(c))[:] for c in o.bound_box]); b=np.c_[b[:,0],b[:,2],-b[:,1]]; lo,hi=b.min(0),b.max(0)
    if 'tail_pad' in o.name or '561-84-82220' in o.name: print(o.name,o.users_collection[0].name,lo.round(3),hi.round(3))
    if 'T3130' in o.name or 'frame_weld' in o.name: continue
    for n,p in P:
        d=np.linalg.norm(np.maximum(np.maximum(lo-p,p-hi),0))
        if d<.10 and (hi-lo).max()<4: print(n,o.name[:60],o.users_collection[0].name,'%.3f'%d,lo.round(2),hi.round(2))
