import bpy,bmesh
import numpy as np, hd785_frame_v3 as F, hd785_frame_dims as D
for sx in (1,-1):
    bm=bmesh.new(); F.rail_ears(bm,sx); print(sx,"вершин",len(bm.verts),"откр",sum(1 for e in bm.edges if len(e.link_faces)!=2),"см3 %.1f"%(bm.calc_volume(signed=True)*1e6))
    q=np.array([v.co[:] for v in bm.verts]); q=np.c_[q[:,0],q[:,2],-q[:,1]]; print(np.round(q.min(0),3),np.round(q.max(0),3))
    # по оболочкам: знак объёма
    seen=set(); neg=0; n=0
    for v0 in bm.verts:
        if v0 in seen: continue
        st=[v0]; seen.add(v0); isl=[]
        while st:
            v=st.pop(); isl.append(v)
            for e in v.link_edges:
                w=e.other_vert(v)
                if w not in seen: seen.add(w); st.append(w)
        vol=0
        for f in {f for v in isl for f in v.link_faces}:
            c=[v.co for v in f.verts]
            for i in range(1,len(c)-1): vol+=c[0].dot(c[i].cross(c[i+1]))/6
        n+=1; neg+=vol<0
    print("оболочек",n,"вывернутых",neg)
