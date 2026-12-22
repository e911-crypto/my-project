"""Глубина взаимного проникновения деталей разных узлов: точки одной сетки внутри другой (луч, чётность в 3 направлениях), мм."""
import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import sys, json, itertools; pass
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import os
bpy.ops.wm.open_mainfile(filepath=os.environ.get("BL","full.blend")); ALL=os.environ.get("ALL"); TH=float(os.environ.get("TH","0.6")); ONLY=os.environ.get("ONLY")
with bpy.data.libraries.load("shell.blend") as (a,b): b.collections=["cab"]
bpy.context.scene.collection.children.link(b.collections[0])
sh=set(o.name for o in b.collections[0].objects)
if os.environ.get("UNDER"):
    with bpy.data.libraries.load("under.blend") as (a,b): b.objects=[n for n in a.objects]
    for o in b.objects:
        if o: bpy.context.scene.collection.objects.link(o); sh.add(o.name)
import hd785_ext_lib as X
pose=json.loads(sys.argv[1]) if len(sys.argv)>1 else {}
bpy.context.view_layer.update()
def lerp(t,x):
    if x<=t[0][0]: return t[0][1]
    for (a,b),(c,d) in zip(t[:-1],t[1:]):
        if x<=c: return b+(d-b)*(x-a)/(c-a) if c>a else d
    return t[-1][1]
for _ in range(4):
    for o in bpy.data.objects:
        if o.get("drive"):
            d=json.loads(o["drive"])
            if d["from"] in pose: pose[d["node"]]=lerp(d["table"],pose[d["from"]])
        if o.get("drives"):
            d=json.loads(o["drives"]); m=json.loads(o["joint"])["node"]
            if m in pose: pose[d["node"]]=lerp(d["table"],pose[m])
if pose: print("поза",{k:round(v,3) for k,v in pose.items()})
if pose: X.pose(list(bpy.data.objects),pose)
O=[o for o in bpy.data.objects if o.type=="MESH"]; D={}
for o in O:
    M=o.matrix_world; vs=[M@v.co for v in o.data.vertices]
    if not vs: continue
    lo=Vector([min(v[i] for v in vs) for i in range(3)]); hi=Vector([max(v[i] for v in vs) for i in range(3)])
    D[o.name]=(o,vs,lo,hi,None)
def tree(n):
    o,vs,lo,hi,t=D[n]
    if t is None: t=BVHTree.FromPolygons(vs,[tuple(p.vertices) for p in o.data.polygons]); D[n]=(o,vs,lo,hi,t)
    return t
dirs=[Vector((0.57,0.31,0.76)).normalized(),Vector((-0.42,0.80,0.43)).normalized(),Vector((0.21,-0.64,0.74)).normalized()]
def inside(t,p):
    k=0
    for d in dirs:
        n=0; q=p.copy()
        while n<60:
            h=t.ray_cast(q,d)
            if h[0] is None: break
            n+=1; q=h[0]+d*1e-6
        k+=n%2
    return k>=2
grp=lambda n: "shell" if n in sh else D[n][0].get("cab_part","?")
moving=set(pose); res=[]
names=list(D)
def rel(n):
    if not moving: return True
    o=D[n][0]; x=o.get("node"); 
    J={json.loads(q[0]["joint"])["node"]:json.loads(q[0]["joint"])["parent"] for q in D.values() if q[0].get("joint")} if not hasattr(rel,"J") else rel.J; rel.J=J
    while x:
        if x in moving: return True
        x=J.get(x)
    return False
R={n:rel(n) for n in names}
for a,b in itertools.combinations(names,2):
    if moving:
        if R[a]==R[b]: continue
    elif not ALL and grp(a)==grp(b): continue
    if ONLY and not any(q in a or q in b for q in ONLY.split(',')): continue
    if ALL and a in sh and b in sh: continue
    if a.startswith(("screw","washer")) or b.startswith(("screw","washer")): continue
    la,ha,lb,hb=D[a][2],D[a][3],D[b][2],D[b][3]
    if any(la[i]>hb[i]-5e-4 or lb[i]>ha[i]-5e-4 for i in range(3)): continue
    ta,tb=tree(a),tree(b)
    if not ta.overlap(tb): 
        continue
    dm=0;c=0
    for x,y,t,l,h in ((a,b,tb,lb,hb),(b,a,ta,la,ha)):
        P=[p for p in D[x][1] if all(l[i]<p[i]<h[i] for i in range(3))]
        for p in P[::max(1,len(P)//400)]:
            if inside(t,p):
                q=t.find_nearest(p); c+=1; dm=max(dm,(q[0]-p).length*1000)
    if dm>TH: res.append((dm,c,a.split("@K")[0],b.split("@K")[0]))
res.sort(reverse=True)
print("пар",len(res)); 
for r in res[:int(os.environ.get("NR","45"))]: print("%.1f мм %d  %s × %s"%r)
