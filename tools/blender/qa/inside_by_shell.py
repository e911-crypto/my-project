import bpy,sys,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[-2]); targets=sys.argv[-1].split(';')
import os
b=bpy.data.objects[os.environ.get('OBJ','body_struct@561-83-88200@T3110-094001')]
bm=bmesh.new(); bm.from_mesh(b.data); bm.transform(b.matrix_world); bm.verts.ensure_lookup_table()
# острова
seen=set(); isl=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        a=st.pop(); comp.append(a)
        for e in a.link_edges:
            o=e.other_vert(a)
            if o.index not in seen: seen.add(o.index); st.append(o)
    isl.append(comp)
print('islands',len(isl))
DIRS=[Vector(d).normalized() for d in ((0.731,0.412,0.544),(-0.377,0.823,0.425),(0.291,-0.518,0.804),(-0.642,-0.335,-0.690),(0.517,0.683,-0.516))]
def inside(t,p):
    v=0
    for d in DIRS:
        n=0;q=p.copy()
        for _ in range(200):
            h=t.ray_cast(q,d)
            if h[0] is None: break
            n+=1;q=h[0]+d*1e-5
        v+=n%2
    return v>=4
for nm in targets:
    o=bpy.data.objects[nm]; P=[o.matrix_world@v.co for v in o.data.vertices]
    lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)])
    for k,comp in enumerate(isl):
        cl=Vector([min(v.co[i] for v in comp) for i in range(3)]); ch=Vector([max(v.co[i] for v in comp) for i in range(3)])
        if any(lo[i]>ch[i] or cl[i]>hi[i] for i in range(3)): continue
        fs=list({f for v in comp for f in v.link_faces})
        idx={v.index:i for i,v in enumerate(comp)}
        t=BVHTree.FromPolygons([v.co.copy() for v in comp],[[idx[v.index] for v in f.verts] for f in fs])
        n=sum(1 for p in P if inside(t,p))
        ne=sum(1 for v in comp for e in v.link_edges if len(e.link_faces)!=2)//2
        print('%s | island %d verts %d x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f open_edges %d inside %d/%d'%(nm[:40],k,len(comp),cl.x,ch.x,cl.z,ch.z,-ch.y,-cl.y,ne,n,len(P)))
