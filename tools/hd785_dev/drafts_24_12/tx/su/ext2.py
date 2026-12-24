# то же для файлов узлов без насоса линии: python3 ext2.py out.npz x0 x1 y0 y1 z0 z1 file[:coll] ...
import sys, bpy, numpy as np
out=sys.argv[1]; b=np.array(list(map(float,sys.argv[2:8]))); NM=[];T=[];I=[];C=[]
for a in sys.argv[8:]:
    f,_,c=a.partition(":")
    with bpy.data.libraries.load(f) as (s,d): d.collections=[c] if c else s.collections
    ob={o for k in d.collections for o in k.all_objects}
    for o in ob: 
        if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    for o in ob:
        if o.type!="MESH" or not o.data.vertices: continue
        me=o.data; v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get("co",v); M=np.array(o.matrix_world); w=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; p=np.stack([w[:,0],w[:,2],-w[:,1]],1)
        if (p.max(0)<b[::2]).any() or (p.min(0)>b[1::2]).any(): continue
        me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get("vertices",t); q=p[t.reshape(-1,3)]
        k=((q.max(1)>b[::2])&(q.min(1)<b[1::2])).all(1)
        if k.any(): NM.append(o.name);C.append(a.split("/")[-1]);T.append(q[k].astype(np.float32));I.append(np.full(k.sum(),len(NM)-1,np.int32))
np.savez(out,names=np.array(NM),colls=np.array(C),tri=np.concatenate(T),idx=np.concatenate(I)); print(len(NM),sum(map(len,T)))
