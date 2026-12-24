import bpy,os,numpy as np
R=os.environ['R']; bpy.ops.wm.open_mainfile(filepath=R+'/show/show_v20.blend',load_ui=False); out={}; names=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render or not len(o.data.vertices): continue
    M=np.array(o.matrix_world); bb=np.array([M[:3,:3]@np.array(c)+M[:3,3] for c in o.bound_box]); lo,hi=bb.min(0),bb.max(0)     # Blender: x, −z, y
    fr=o.name.startswith('frame_weldment'); ok=lambda a,b: hi[0]>a and lo[0]<b and -lo[1]>2.2 and -hi[1]<3.3 and hi[2]>1.9 and lo[2]<3.2
    if not fr and not (ok(1.0,2.0) or ok(-2.0,-1.0)): continue
    a=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); p=a.reshape(-1,3)@M[:3,:3].T+M[:3,3]; p=np.c_[p[:,0],p[:,2],-p[:,1]]
    o.data.calc_loop_triangles(); t=np.empty(len(o.data.loop_triangles)*3,np.int32); o.data.loop_triangles.foreach_get('vertices',t)
    i=len(names); names.append(o.name+'|'+','.join(c.name for c in o.users_collection)); out['v%d'%i]=p.astype(np.float32); out['t%d'%i]=t.reshape(-1,3)
np.savez(R+'/tx/fnd/near.npz',names=np.array(names),**out); print(len(names)); print('\n'.join(names))
