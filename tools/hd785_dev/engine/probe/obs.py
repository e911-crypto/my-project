# свободный просвет между головками для вертикальной (вдоль оси ряда) трубы: карта x × lat, минимальное расстояние до всех деталей на h 3…240
import bpy,sys,re,os,numpy as np
from scipy.spatial import cKDTree
import hd785_block as HB
U=os.environ["R"]+"/n8/u/"; P=[];N=[]
for f in ("heads","injection","rails","spill","harness","intake","exh","tpipes","pumpdrive","fuelsup","turbo","fuelsup","emix","shield","breather"):
    if not os.path.exists(U+f+".blend"): print(">> нет",f); continue
    with bpy.data.libraries.load(U+f+".blend") as (a,b): b.objects=list(a.objects)
    bpy.context.view_layer.update()
    for o in b.objects:
        if o is None or o.type!="MESH" or re.search("tp_oil_drain|tp_oil_tube|tp_oil_bracket|tp_oil_clamp|tp_oil_nipple|tp_joint_bolt|tp_o_ring|tp_oring|tp_bolt",o.name): continue
        m=np.array(o.matrix_basis); v=np.array([x.co[:] for x in o.data.vertices])@m[:3,:3].T+m[:3,3]; v=v*1e3
        if v[:,0].max()<-280 or v[:,0].min()>300 or v[:,2].max()<440: continue
        e=np.array([x.vertices[:] for x in o.data.edges]); l=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1); X=[v]
        for (a,b2),q in zip(e[l>4],l[l>4]): t=np.linspace(0,1,int(q/3)+2)[1:-1,None]; X.append(v[a]*(1-t)+v[b2]*t)
        v=np.concatenate(X); P.append(np.stack([v[:,0],v[:,2],-v[:,1]],1)); N+= [o.name[:30]]*0; N.append((o.name[:34],len(v)))
P=np.concatenate(P); nm=np.repeat(np.arange(len(N)),[n for _,n in N]).astype(np.int16)
import json
q=(P[:,0]>-300)&(P[:,0]<320)&(P[:,1]>440)&(P[:,1]<790)&(abs(P[:,2])>60)&(abs(P[:,2])<470); P=P[q].astype(np.float32); nm=nm[q]
k=np.unique(np.round(P/1.0).astype(np.int32),axis=0,return_index=True)[1]; np.save(os.environ["R"]+"/n8/obs.npy",P[k]); np.save(os.environ["R"]+"/n8/obs_i.npy",nm[k]); json.dump([a for a,_ in N],open(os.environ["R"]+"/n8/obs_n.json","w")); print(">> точек",len(k))
