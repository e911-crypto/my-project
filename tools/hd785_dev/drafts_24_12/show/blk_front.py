import bpy, numpy as np, hd785_engine_pose as EP
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/w520/show/blk8.blend')
M=np.array(EP.matrix().inverted()); r=[]
for o in bpy.data.collections['blk'].all_objects:
    if o.type!='MESH' or not o.data.vertices: continue
    n=len(o.data.vertices); c=np.empty(n*3); o.data.vertices.foreach_get('co',c); w=np.c_[c.reshape(-1,3),np.ones(n)]@np.array(o.matrix_world).T; e=w@M.T
    a,b=e[:,:3].min(0),e[:,:3].max(0); r.append((o.name,a,b))
# оси двигателя: X назад, Y вбок (правый +), Z вверх
print('перед, левый борт: X<-0.45, Y<-0.25')
for n,a,b in sorted(r,key=lambda t:-np.prod(t[2]-t[1])):
    if a[0]<-0.5 and a[1]<-0.22 and (b-a).max()>0.09 and b[2]>-0.1: print('%-58s X %.3f..%.3f Y %.3f..%.3f Z %.3f..%.3f'%(n[:58],a[0],b[0],a[1],b[1],a[2],b[2]))
