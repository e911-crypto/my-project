"""Стенд коллекторов: было / стало — объём, род, незамкнутые рёбра, габарит."""
import sys;sys.path.insert(0,'/home/user/my-project/tools/blender');sys.path.insert(0,'/tmp/claude-0/s/704453742176/scratchpad/eng3/')
import _guard;_guard.cap(1200)
import bpy,bmesh,mlib,numpy as np,importlib.util
spec=importlib.util.spec_from_file_location('im',sys.argv[1]);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
M=mlib.std_mats()
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
C=bpy.data.collections.new('t');bpy.context.scene.collection.children.link(C)
m.build_intake(C,M); from eq import bl_vt,save_npz,S
L=[]
for o in C.objects:
    n,v,t=bl_vt(o); L.append((n,v,t)); b=bmesh.new();b.from_mesh(o.data); e=sum(not q.is_manifold for q in b.edges)
    if 'intake_manifold@' in n or e: 
        seen=set();k=0
        for s in b.verts:
            if s in seen: continue
            k+=1;st=[s];seen.add(s)
            while st:
                q=st.pop()
                for ed in q.link_edges:
                    w=ed.other_vert(q)
                    if w not in seen: seen.add(w);st.append(w)
        chi=len(b.verts)-len(b.edges)+len(b.faces); print(n[:52],'объём %.1f см3'%abs(b.calc_volume()*1e6),'незамкнутых',e,'оболочек',k,'род',(2*k-chi)//2,'граней',len(b.faces),np.round(v.min(0)*1e3).tolist(),np.round(v.max(0)*1e3).tolist())
    b.free()
save_npz('out_%s.npz'%sys.argv[2],L); print('деталей',len(L))
