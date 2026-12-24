# новые детали × соседи сцены (cooling, cowl, guards, front_support) у пьедесталов: пары граней и глубина вершин
import bpy,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/fx/cwp.blend")
new=[o for c in ("cowl","cooling","pads") for o in bpy.data.collections[c].objects]
NEW=("pedestal@","guard@561-84-8B320"); fresh={o.name for o in new}
with bpy.data.libraries.load(R+"/show/show_v16.blend") as (a,b): b.collections=[c for c in a.collections if c in ("cooling","cowl","guards","front_support")]
for c in b.collections: bpy.context.scene.collection.children.link(c)
bpy.context.view_layer.update()
def T(o): return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
def bb(o):
    P=np.array([(o.matrix_world@Vector(c))[:] for c in o.bound_box]); return P.min(0),P.max(0)
old=[]
for c in b.collections:
    for o in c.all_objects:
        if o.type!="MESH" or not len(o.data.vertices): continue
        n=o.name
        if n.startswith(("pedestal@","guard@561-84-8B320")) or "@C0110-019004" in n or "@M3110-028001" in n or "01010-81640@M3110" in n or "81142" in n or "01643-31645@M3110" in n or "01010-81645@C0110-019011" in n or "01643-31645@C0110-019011" in n: continue
        lo,hi=bb(o)
        
        old.append(o)
print("соседей",len(old),"новых",len(new))
TN=[(o,T(o),bb(o)) for o in new]; TO=[(o,T(o),bb(o)) for o in old]
def dep(o,t):
    m=0
    for v in o.data.vertices:
        p=o.matrix_world@v.co; q=t.find_nearest(p,0.03)
        if q[0] is None: continue
        if (p-q[0]).dot(q[1])<0:
            n=sum(1 for d in ((.31,.52,.79),(-.61,.33,.72),(.17,-.83,.53)) if cnt(t,p,Vector(d))%2)
            if n>=2: m=max(m,(p-q[0]).length)
    return m*1e3
def cnt(t,p,d):
    d=d.normalized(); k=0
    while k<60:
        h=t.ray_cast(p,d)
        if h[0] is None: break
        k+=1; p=h[0]+d*1e-6
    return k
seen=0
for i,(o,t,(l,h)) in enumerate(TN):
    for o2,t2,(l2,h2) in TN[i+1:]+TO:
        if (l>h2+1e-4).any() or (l2>h+1e-4).any(): continue
        n=len(t.overlap(t2))
        if n:
            da,db=dep(o,t2),dep(o2,t)
            if max(da,db)<0.3 and not (o.name.startswith("baffle") and "guard" in o2.name or o.name.startswith("guard") and "baffle" in o2.name): continue
            print("%-34s × %-44s граней %4d  глубина %.2f / %.2f мм"%(o.name[:34],o2.name[:44],n,da,db)); seen+=1
print("пар",seen)
