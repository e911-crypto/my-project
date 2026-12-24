import bpy,os,numpy as np, hd785_frame_v3 as F
R=os.environ["R"]
with bpy.data.libraries.load(R+"/frame_b16/frame_v3.blend") as (a,b): b.objects=["frame_v3"]
o=b.objects[0]; n=len(o.data.vertices); v=np.empty(n*3,np.float32); o.data.vertices.foreach_get("co",v); v=v.reshape(-1,3); mw=np.array(o.matrix_world); v=v@mw[:3,:3].T+mw[:3,3]
P=np.c_[v[:,0],v[:,2],-v[:,1]]
s=(P[:,0]>0.74)&(P[:,0]<0.93)&(P[:,1]>1.93)&(P[:,1]<2.05)&(P[:,2]>1.95)&(P[:,2]<2.30); print("Т вершин у кромки L.H.",s.sum(),"всего",n)
idx=np.where(s)[0]; fn=F.tower_fn(False); d=np.asarray(fn(P[idx])); print("Т отклонение вершин от поля, мм: 50/90/99/макс",np.round(np.percentile(abs(d)*1000,[50,90,99,100]),2))
# рёбра длиннее 25 мм в зоне
e=np.empty(len(o.data.edges)*2,np.int64); o.data.edges.foreach_get("vertices",e); e=e.reshape(-1,2); k=s[e].all(1); L=np.linalg.norm(P[e[k,0]]-P[e[k,1]],axis=1)*1000; print("Т рёбер",k.sum(),"длина 50/90/макс",np.round(np.percentile(L,[50,90,100]),1))
# середины рёбер относительно поля
mid=(P[e[k,0]]+P[e[k,1]])/2; dm=np.asarray(fn(mid))*1000; i=np.argsort(-abs(dm))[:8]; print("Т середины рёбер от поля: 50/90/99/макс",np.round(np.percentile(abs(dm),[50,90,99,100]),2))
for j in i: print("Т ",mid[j].round(3),"%.2f мм, длина %.0f"%(dm[j],L[j]))
# сечения поля: x наружу у верха кромки
for z in (2.0,2.05,2.10,2.15,2.2):
    r=[]
    for y in np.arange(1.950,1.990,0.003):
        X=np.arange(0.95,0.72,-0.0005); q=np.asarray(fn(np.c_[X,np.full_like(X,y),np.full_like(X,z)])); j=np.where(q<0)[0]; r.append("%.0f"%(X[j[0]]*1000) if len(j) else "-")
    print("Т z %.2f:"%z,*r)
