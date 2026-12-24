import bpy,os,numpy as np
R=os.environ["R"]
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(R+"/sim/st/eng_ad.blend") as (a,d): d.objects=[n for n in a.objects if n.startswith("starter_")]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); V=[]
for o in d.objects:
    v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",v); m=np.array(o.matrix_world); e=np.array([q.vertices[:] for q in o.data.edges]); v=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    p=np.concatenate([v[e[:,0]]*(1-t)+v[e[:,1]]*t for t in np.linspace(0,1,9)]); V.append(p)
V=np.concatenate(V)*1e3
for x in range(596,646,4):
    s=V[(V[:,0]>=x)&(V[:,0]<x+4)&(V[:,1]<-300)]; print(x,[ (lambda q:round(float(-q[:,1].min()),1) if len(q) else None)(s[(s[:,2]>=z)&(s[:,2]<z+5)]) for z in range(100,145,5)])
