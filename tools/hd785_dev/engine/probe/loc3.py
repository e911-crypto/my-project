"""loc2.py <blend> 'A' 'B' [мин. мм] …пары подряд — вершины A внутри B и B внутри A: рамка в мм двигателя (x; y; z) и глубина."""
import bpy,sys,re,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update(); D=[o for o in bpy.data.objects if o.type=="MESH"]; a=sys.argv[2:]
C={}
def T(o):
    if o.name not in C:
        v=[o.matrix_world@q.co for q in o.data.vertices]; C[o.name]=(np.array(v),BVHTree.FromPolygons(v,[tuple(p.vertices) for p in o.data.polygons]))
    return C[o.name]
def ins(A,B):
    va,_=T(A); vb,t=T(B); lo=vb.min(0); hi=vb.max(0); va=va[((va>lo)&(va<hi)).all(1)]; out=[]
    for p in va:
        p=Vector(p); c,n,i,d=t.find_nearest(p)
        if d<4e-4 or (p-c).dot(n)>0: continue
        k=0
        for r in ((.31,.52,.79),(-.61,.23,.75),(.4,-.8,.45)):
            r=Vector(r).normalized(); q=p.copy(); m=0
            while m<60:
                h=t.ray_cast(q,r)
                if h[0] is None: break
                m+=1; q=h[0]+r*1e-6
            k+=m%2
        if k>=2: out.append((p.x*1e3,p.z*1e3,-p.y*1e3,d*1e3))
    if "V" in __import__("os").environ:
        z=np.array(out); print(z[np.argsort(-z[:,3])][:18].round(1).tolist() if len(z) else "")
    return np.array(out)
for i in range(0,len(a),2):
    for A in [o for o in D if re.search(a[i],o.name)]:
        for B in [o for o in D if re.search(a[i+1],o.name) and o is not A]:
            for p,q in ((A,B),(B,A)):
                r=ins(p,q)
                if len(r) and r[:,3].max()>.6: b=r[r[:,3]>.5]; print("%s в %s: %d т., до %.2f мм, x %.0f…%.0f y %.0f…%.0f z %.0f…%.0f"%(p.name[:38],q.name[:38],len(b),b[:,3].max(),b[:,0].min(),b[:,0].max(),b[:,1].min(),b[:,1].max(),b[:,2].min(),b[:,2].max()))
