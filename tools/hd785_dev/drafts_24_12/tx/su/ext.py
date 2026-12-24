# треугольники сцены в коробе машины → npz (имена, треугольники); python3 ext.py <blend> <out.npz> x0 x1 y0 y1 z0 z1
import sys, bpy, numpy as np, re
f,out=sys.argv[1:3]; b=np.array(list(map(float,sys.argv[3:9])))
bpy.ops.wm.open_mainfile(filepath=f,load_ui=False); bpy.context.view_layer.update()
NM=[];T=[];I=[];C=[]
for o in bpy.data.objects:
    if o.type!="MESH" or not o.data.vertices: continue
    c=o.users_collection[0].name if o.users_collection else "-"
    if re.match(r"hyd_su|pto_pump_x",o.name): continue
    me=o.data; n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get("co",v); M=np.array(o.matrix_world); w=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    p=np.stack([w[:,0],w[:,2],-w[:,1]],1)
    if (p.max(0)<b[::2]).any() or (p.min(0)>b[1::2]).any(): continue
    me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get("vertices",t); q=p[t.reshape(-1,3)]
    k=((q.max(1)>b[::2])&(q.min(1)<b[1::2])).all(1)
    if k.any(): NM.append(o.name);C.append(c);T.append(q[k].astype(np.float32));I.append(np.full(k.sum(),len(NM)-1,np.int32))
np.savez(out,names=np.array(NM),colls=np.array(C),tri=np.concatenate(T),idx=np.concatenate(I)); print(len(NM),sum(map(len,T)))
