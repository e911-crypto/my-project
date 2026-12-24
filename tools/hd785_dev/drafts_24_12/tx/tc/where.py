"""where.py файл.blend — места пересечений глубже 0,3 мм (u, v, w) по спорным парам"""
import bpy,sys,re,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update(); O={o.name:o for o in bpy.data.collections["tc"].objects}
def geo(o):
    me=o.data; V=np.empty(len(me.vertices)*3); me.vertices.foreach_get("co",V); M=np.array(o.matrix_world); V=(V.reshape(-1,3)@M[:3,:3].T+M[:3,3])*1e3; me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get("vertices",T); return V,T.reshape(-1,3)
C={}
def get(n):
    if n not in C:
        V,T=geo(O[n]); C[n]=(V,T,BVHTree.FromPolygons(V.tolist(),T.tolist()))
    return C[n]
D=[Vector(x).normalized() for x in ((.31,.52,.79),(-.71,.33,.62),(.45,-.81,.37))]
def inside(b,p):
    k=0
    for d in D:
        n=0; q=Vector(p)
        while True:
            h=b.ray_cast(q,d)
            if h[0] is None: break
            n+=1; q=h[0]+d*1e-3
        k+=n%2
    return k>=2
for l in open(sys.argv[2]):
    if not l.startswith("IN"): continue
    m=re.match(r"IN\s+([\d.]+) мм\s+(\d+) верш\.\s+(\S.*?)\s+x\s+(.*)",l); a,b=m[3].strip(),m[4].strip()
    if re.match("bolt|plug",a) and float(m[1])<1.1: continue
    if a not in O or b not in O: print("нет",a,b); continue
    for x,y in ((a,b),(b,a)):
        V=get(x)[0]; B=get(y); lo,hi=B[0].min(0),B[0].max(0); W=V[((V>lo)&(V<hi)).all(1)]; R=[]
        if len(W)>6000: W=W[np.random.default_rng(0).choice(len(W),6000,False)]
        for p in W:
            h=B[2].find_nearest(Vector(p))
            if h[3]>0.3 and inside(B[2],p): R.append((h[3],*p))
        if R:
            R=np.array(R); i=R[:,0].argmax(); f=lambda c:"(%.1f; %.1f; %.1f)"%(c[1],c[3],-c[2]); lo,hi=R.min(0),R.max(0)
            print("%.2f  %s в %s  точек %d, глубже всего %s; рамка u %.1f…%.1f v %.1f…%.1f w %.1f…%.1f"%(R[i,0],x.replace("@F3300-","/"),y.replace("@F3300-","/"),len(R),f(R[i]),lo[1],hi[1],lo[3],hi[3],-hi[2],-lo[2]))
