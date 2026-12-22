"""Соседи узла в сцене: точки поверхности деталей стенда (шаг 6 мм) против облака сцены; печать — расстояние (± 6 мм), деталь сцены, деталь узла, точка. clash.py узел.blend [R=0.012] [skip-regex]"""
import bpy,sys,numpy as np,re,collections; sys.path.insert(0,(__import__("os").environ.get("HD785_EL",__import__("os").environ["HD785_WORK"]+"/el")+"/env")); from envq import *
R=float(sys.argv[2]) if len(sys.argv)>2 else .012; sk=re.compile(sys.argv[3]) if len(sys.argv)>3 else None
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); O=off(R); best={}; rng=np.random.default_rng(1)
for o in bpy.data.objects:
    if o.type!="MESH" or not len(o.data.vertices): continue
    me=o.data; n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get("co",v); M=np.array(o.matrix_world); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; v=np.stack([v[:,0],v[:,2],-v[:,1]],1)
    me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get("vertices",T); T=T.reshape(-1,3); A,B,C=v[T[:,0]],v[T[:,1]],v[T[:,2]]; ar=.5*np.linalg.norm(np.cross(B-A,C-A),axis=1); q=(ar/36e-6*1.5).astype(int); m=q>0; r=np.repeat(np.nonzero(m)[0],q[m]); s,w=rng.random(len(r)),rng.random(len(r)); f=s+w>1; s[f]=1-s[f]; w[f]=1-w[f]
    P=np.concatenate([v,A[r]+(B-A)[r]*s[:,None]+(C-A)[r]*w[:,None]]); _,u=np.unique(np.round(P/.006).astype(int),axis=0,return_index=True); P=P[u]
    for e in O:
        k=key(np.round(P/H).astype(np.int64)+e); a,b=np.searchsorted(K,k,"left"),np.searchsorted(K,k,"right"); h=np.nonzero(b>a)[0]
        if not len(h): continue
        d=np.linalg.norm((np.round(P[h]/H)+e)*H-P[h],axis=1)
        for x,y in zip(h,d):
            for j in I[a[x]:b[x]]:
                if j not in best or y<best[j][0]: best[j]=(y,o.name,P[x])
r=sorted((round(float(v[0])*1000,1),NAMES[j][:62],v[1][:46],[round(float(x),3) for x in v[2]]) for j,v in best.items() if not (sk and sk.search(NAMES[j])))
print("СОСЕДЕЙ",len(r)); [print(*x) for x in r[:int(__import__("os").environ.get("TOP","45"))]]
