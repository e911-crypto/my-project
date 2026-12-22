"""Точки поверхности всех деталей сцены (шаг 8 мм) для трасс жгутов «на бумаге»: env.npz — xyz (оси машины, мм, int16), id; names.json — имена."""
import bpy, numpy as np, json, sys, os, time
F=(__import__("os").environ["HD785_WORK"]+"/show/show_eng.blend"); OUT=(__import__("os").environ.get("HD785_EL",__import__("os").environ["HD785_WORK"]+"/el")+"/env/"); H=0.008
with bpy.data.libraries.load(F) as (a,b): names=list(a.objects); cols=list(a.collections)
print(len(names),cols[:60],flush=True); N=[];PT=[];ID=[];BB=[]; t=time.time()
for i in range(0,len(names),700):
    with bpy.data.libraries.load(F) as (a,b): b.objects=names[i:i+700]
    obs=[o for o in b.objects if o and o.type=="MESH"]
    for o in obs: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    for o in obs:
        me=o.data; n=len(me.vertices)
        if not n: continue
        v=np.empty(n*3,np.float32); me.vertices.foreach_get("co",v); v=v.reshape(-1,3); M=np.array(o.matrix_world,np.float32); v=v@M[:3,:3].T+M[:3,3]; v=np.stack([v[:,0],v[:,2],-v[:,1]],1)
        me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get("vertices",T); T=T.reshape(-1,3)
        k=len(N); N.append(o.name.split(".0")[0] if False else o.name); BB.append([*v.min(0).round(4).tolist(),*v.max(0).round(4).tolist()])
        P=[v]; A,B,C=v[T[:,0]],v[T[:,1]],v[T[:,2]]; ar=.5*np.linalg.norm(np.cross(B-A,C-A),axis=1); m=ar>H*H*.5
        if m.any():
            A,B,C,ar=A[m],B[m],C[m],ar[m]; q=np.minimum((ar/(H*H)*2.0).astype(int)+1,200000); r=np.repeat(np.arange(len(q)),q); rng=np.random.default_rng(1); s,w=rng.random(len(r),np.float32),rng.random(len(r),np.float32); fl=s+w>1; s[fl]=1-s[fl]; w[fl]=1-w[fl]; P.append(A[r]+(B-A)[r]*s[:,None]+(C-A)[r]*w[:,None])
        P=np.concatenate(P); g=np.unique(np.round(P/H).astype(np.int16),axis=0); PT.append(g); ID.append(np.full(len(g),k,np.int32))
    for o in obs: bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True); print(i,len(N),sum(map(len,PT)),"%.0f"%(time.time()-t),flush=True)
np.savez_compressed(OUT+"env.npz",p=np.concatenate(PT),i=np.concatenate(ID)); json.dump({"names":N,"bb":BB,"H":H},open(OUT+"names.json","w"))
