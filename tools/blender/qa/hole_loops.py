"""Отверстия детали до и после пересборки (24.12.2026): python3 hole_loops.py <начало имени> <было.blend> <стало.blend>
Ищет круглые замкнутые контуры острых рёбер R 2…70 мм и печатает пропавшие и новые: (x; y; z), R в мм, оси машины.
Число деталей и масса потерянного отверстия не видят: 24.12.2026 так пропал порт всасывания гидробака."""
import math
import sys

import bpy  # первым: bmesh без него не находится
import bmesh
import numpy as np

def loops(f):
    with bpy.data.libraries.load(f) as (a,b): b.objects=[n for n in a.objects if n.startswith(sys.argv[1])]
    o=b.objects[0]; bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-6)
    E={e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(40)}; A={}
    for e in E:
        for v in e.verts: A.setdefault(v,[]).append(e)
    seen=set(); out=[]
    for s in A:
        if s in seen: continue
        st=[s]; c=[]
        while st:
            v=st.pop()
            if v in seen: continue
            seen.add(v); c.append(v); st+=[e.other_vert(v) for e in A[v]]
        if len(c)<10 or len(c)>400: continue
        P=np.array([v.co[:] for v in c]); m=(P.min(0)+P.max(0))/2; r=np.linalg.norm(P-m,axis=1)
        if .002<r.mean()<.07 and r.std()/r.mean()<.06: out.append((round(m[0]*1000),round(m[2]*1000),round(-m[1]*1000),round(r.mean()*1000,1)))
    return sorted(set(out)),len(bm.verts)
a,na=loops(sys.argv[2]); b,nb=loops(sys.argv[3]); print("контуров было",len(a),"стало",len(b),"вершин",na,nb)
near=lambda p,L:any(abs(p[0]-q[0])<4 and abs(p[1]-q[1])<4 and abs(p[2]-q[2])<4 and abs(p[3]-q[3])<1.5 for q in L)
print("ПРОПАЛИ:"); [print("  ",p) for p in a if not near(p,b)]
print("НОВЫЕ:"); [print("  ",p) for p in b if not near(p,a)]
