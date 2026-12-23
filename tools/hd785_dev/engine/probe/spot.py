# место касания пар в файле: spot.py <blend> "A|B" … — точки A внутри B и B внутри A (мм, оси двигателя x y z), глубина
import bpy,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
PR=[p.split("|") for p in sys.argv[2:]]; W={q for p in PR for q in p}
with bpy.data.libraries.load(sys.argv[1]) as (a,b): b.objects=[n for n in a.objects if any(n.startswith(w) for w in W)]
OB=[o for o in b.objects if o.type=="MESH"]
for o in OB: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); C={}
def T(o):
    if o.name not in C:
        me=o.data; m=np.array(o.matrix_world); v=np.array([x.co[:] for x in me.vertices])@m[:3,:3].T+m[:3,3]; e=np.array([x.vertices[:] for x in me.edges]); l=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1); X=[v]
        for (a,b),q in zip(e[l>.002],l[l>.002]): t=np.linspace(0,1,int(q/.0015)+2)[1:-1,None]; X.append(v[a]*(1-t)+v[b]*t)
        C[o.name]=(BVHTree.FromPolygons(v.tolist(),[p.vertices[:] for p in me.polygons]),v,np.concatenate(X))
    return C[o.name]
D=[Vector(v).normalized() for v in ((.31,.52,.79),(-.71,.33,.62),(.45,-.81,.37))]
def ins(t,p):
    k=0
    for d in D:
        q=Vector(p); n=0
        while n<400:
            h=t.ray_cast(q,d)
            if h[0] is None: break
            n+=1; q=h[0]+d*1e-6
        k+=n%2
    return k>=2
for a,b in PR:
    for A in [o for o in OB if o.name.startswith(a)]:
        for B in [o for o in OB if o.name.startswith(b)]:
            for P,Q in ((A,B),(B,A)):
                tp,vp,xp=T(P); tq,vq,xq=T(Q); k=((xp>vq.min(0))&(xp<vq.max(0))).all(1); c=xp[k]
                if not len(c): continue
                if len(c)>6000: c=c[np.random.default_rng(1).choice(len(c),6000,False)]
                r=[(tq.find_nearest(Vector(p))[3]*1e3,p[0]*1e3,p[2]*1e3,-p[1]*1e3) for p in c if ins(tq,p)]
                if r:
                    r=np.array(r); r=r[r[:,0]>.3]
                    if len(r): print(">> %s в %s %.2f  x%.0f…%.0f y%.0f…%.0f z%.0f…%.0f n%d"%(P.name[:30],Q.name[:30],r[:,0].max(),*sum(([r[:,j].min(),r[:,j].max()] for j in (1,2,3)),[]),len(r)))
