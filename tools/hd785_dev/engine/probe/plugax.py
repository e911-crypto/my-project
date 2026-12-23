import bpy,sys,numpy as np,re
f,rx=sys.argv[1:3]
with bpy.data.libraries.load(f,link=False) as (a,b): b.objects=[n for n in a.objects if re.search(rx,n)]
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in b.objects:
    v=np.array([tuple(o.matrix_world@q.co) for q in o.data.vertices])*1e3; v=np.stack([v[:,0],v[:,2],-v[:,1]],1); c=v.mean(0)
    # ось: направление, вдоль которого радиальный разброс минимален
    u,s,w=np.linalg.svd(v-c); best=None
    for ax in list(w)+[np.eye(3)[i] for i in range(3)]:
        t=(v-c)@ax; r=np.linalg.norm((v-c)-np.outer(t,ax),axis=1); k=r>r.max()*.97
        if best is None or np.std(t[k])/np.ptp(t)<best[0]: best=(np.std(t[k])/np.ptp(t),ax,t,r,k)
    _,ax,t,r,k=best; s=np.sign(np.median(t[k])-(t.min()+t.max())/2) or 1
    ax=ax*s; t=t*s; print(o.name[:44],"центр",c.round(1),"ось",ax.round(3),"t",t.min().round(1),t.max().round(1),"опора",t[k].min().round(1),"rmax",r.max().round(1))
