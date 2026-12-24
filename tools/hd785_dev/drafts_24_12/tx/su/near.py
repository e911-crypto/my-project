# какие детали проходят через короб (x0..x1, y0..y1, z0..z1) машины: python3 near.py <blend> <unit 0/1> x0 x1 y0 y1 z0 z1
import sys, bpy, numpy as np
from mathutils import Matrix
import hd785_tx_mount as TM
f,u=sys.argv[1],int(sys.argv[2]); b=list(map(float,sys.argv[3:9]))
with bpy.data.libraries.load(f) as (s,d): d.objects=s.objects
for o in d.objects:
    if o and o.type=="MESH": bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
T=np.array(TM.to_machine()) if u else np.eye(4)
res=[]
for o in d.objects:
    if not o or o.type!="MESH" or not o.data.vertices: continue
    n=len(o.data.vertices); v=np.empty(n*3,np.float32); o.data.vertices.foreach_get("co",v); v=v.reshape(-1,3)
    M=T@np.array(o.matrix_world); w=v@M[:3,:3].T+M[:3,3]
    x,y,z=w[:,0],w[:,2],-w[:,1]
    k=(x>b[0])&(x<b[1])&(y>b[2])&(y<b[3])&(z>b[4])&(z<b[5])
    if k.any(): res.append((int(k.sum()),o.name,x[k].min(),x[k].max(),y[k].min(),y[k].max(),z[k].min(),z[k].max()))
res.sort(key=lambda t:-t[3])
for r in res[:40]: print("%6d %-52s x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f"%(r[0],r[1][:52],*r[2:]))
print(len(res))
