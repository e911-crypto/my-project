import bpy, bmesh, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import os
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.environ.get("OUT", "."), os.environ.get("BLEND", "eng.blend")))
bpy.context.view_layer.update()
ms=[o for o in bpy.data.objects if o.type=='MESH']
FG=("F3500-011016A","F3500-011019","F3500-011020B","F3500-011021B","F3500-011022")
def fig(o): return o.name.split('@')[-1].split('.')[0]
SUB=[q for q in os.environ.get('SUB','').split(',') if q]
A=[o for o in ms if any(o.name.startswith(q) for q in SUB)] if SUB else ms
print('A',len(A),'ALL',len(ms))
def box(o):
    b=[o.matrix_world@Vector(c) for c in o.bound_box]; return [min(v[i] for v in b) for i in range(3)],[max(v[i] for v in b) for i in range(3)]
BB={o.name:box(o) for o in ms}
T={}
def tr(o):
    if o.name not in T:
        bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.triangulate(bm,faces=bm.faces[:]); T[o.name]=BVHTree.FromBMesh(bm); bm.free()
    return T[o.name]
def raw1(a,b):
    c=a.copy(); c.data=a.data.copy(); bpy.context.scene.collection.objects.link(c)
    m=c.modifiers.new('b','BOOLEAN'); m.operation='INTERSECT'; m.solver='EXACT'; m.object=b
    me=c.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); v=0.0
    P=[c.matrix_world@x.co for x in me.vertices]
    if P:
        cen=sum(P,Vector())/len(P)                      # объём от центра результата: листы нулевой толщины дают 0
        for p in me.polygons:
            pts=[P[k]-cen for k in p.vertices]
            for kk in range(1,len(pts)-1): v+=pts[0].dot(pts[kk].cross(pts[kk+1]))/6.0
    bpy.data.objects.remove(c,do_unlink=True); return abs(v)
def vol(o):
    bm=bmesh.new(); bm.from_mesh(o.data); v=abs(bm.calc_volume(signed=True)); bm.free(); return v
def inside(pt,o):
    # чётность пересечений луча с замкнутой сеткой, три направления — большинство
    t=tr(o); k=0
    for d in (Vector((0.5713,0.5791,0.5816)),Vector((-0.3127,0.8963,0.3141)),Vector((0.8071,-0.1933,0.5578)),Vector((-0.6619,-0.2371,-0.7111)),Vector((0.1237,-0.7411,0.6599))):
        n=0; p=pt.copy()
        while True:
            h=t.ray_cast(p,d)
            if h[0] is None: break
            n+=1; p=h[0]+d*1e-6
        k+=n%2
    return k>=4
def raw(a,b):
    v=raw1(a,b)
    if v>3e-7: v=min(v,raw1(b,a))                       # сбой решателя в одну сторону — перепроверка в обратную
    if v>0.9*min(vol(a),vol(b)):                       # «пересечение» больше меньшей детали — сбой решателя: проверка точками
        ia=sum(inside(a.matrix_world@x.co,b) for x in a.data.vertices); ib=sum(inside(b.matrix_world@x.co,a) for x in b.data.vertices)
        print('SOLVER-FAIL %s <-> %s: вершин внутри %d / %d'%(a.name,b.name,ia,ib))
        if ia==0 and ib==0: return 0.0
    return v
def nm(o):
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-6)
    n=sum(1 for e in bm.edges if not e.is_manifold); bm.free(); return n
print('NM',[(o.name,nm(o)) for o in A if nm(o)])
done=set(); n=0; tot=0.0; nb={o.name:0 for o in A}
for a in A:
    for b in ms:
        if a is b or (b.name,a.name) in done: continue
        done.add((a.name,b.name))
        (a0,a1),(b0,b1)=BB[a.name],BB[b.name]
        if not all(a0[i]<=b1[i]+0.0006 and b0[i]<=a1[i]+0.0006 for i in range(3)): continue
        # сосед в пределах 0,6 мм
        if not nb[a.name] or (b.name in nb and not nb[b.name]):
            tb=tr(b); bm=a.data; near=False
            for vtx in list(bm.vertices)[::max(1,len(bm.vertices)//400)]:
                r=tb.find_nearest(a.matrix_world@vtx.co, 0.0006)
                if r[0] is not None: near=True; break
            if not near:
                ta=tr(a)
                for vtx in list(b.data.vertices)[::max(1,len(b.data.vertices)//400)]:
                    r=ta.find_nearest(b.matrix_world@vtx.co, 0.0006)
                    if r[0] is not None: near=True; break
            if near:
                nb[a.name]+=1
                if b.name in nb: nb[b.name]+=1
        if not all(a0[i]<=b1[i] and b0[i]<=a1[i] for i in range(3)): continue
        if not tr(a).overlap(tr(b)): continue
        nb[a.name]+=1
        if b.name in nb: nb[b.name]+=1
        v=raw(a,b)
        if v>3e-7:
            n+=1; tot+=v; print('HIT %.1f cm3 %s <-> %s [%s]'%(v*1e6,a.name,b.name,b.get('grp')))
print('HITS',n,'VOL %.0f cm3'%(tot*1e6))
print('FLOAT',[k for k,v in nb.items() if not v])
