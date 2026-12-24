import sys; import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); dg=bpy.context.evaluated_depsgraph_get()
def pts(o,h=.004):
    me=o.data; M=np.array(o.matrix_world); v=np.array([x.co[:] for x in me.vertices]); v=v@M[:3,:3].T+M[:3,3]; E=np.array([e.vertices[:] for e in me.edges]); out=[v]
    a,b=v[E[:,0]],v[E[:,1]]; L=np.linalg.norm(b-a,axis=1)
    for i in np.nonzero(L>h)[0]:
        n=int(L[i]/h); t=np.arange(1,n+1)/(n+1); out.append(a[i]+(b[i]-a[i])*t[:,None])
    return np.concatenate(out)
def bvh(o):
    M=o.matrix_world; return BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
D=[Vector(d).normalized() for d in ((.31,.52,.79),(-.61,.33,-.72),(.13,-.87,.47))]
def ins(T,p):
    c=0
    for d in D:
        n=0;q=p.copy()
        while True:
            h=T.ray_cast(q,d)
            if h[0] is None: break
            n+=1; q=h[0]+d*1e-6
        c+=n%2
    return c>=2
f=lambda s:next(o for o in bpy.data.objects if s in o.name)
for pr in sys.argv[2:]:
    a,b=[f(s) for s in pr.split('+')]
    for A,B in ((a,b),(b,a)):
        T=bvh(B); w=np.array([v.co for v in T and [B.matrix_world@x.co for x in B.data.vertices]] ) if False else np.array([(B.matrix_world@x.co)[:] for x in B.data.vertices]); lo,hi=w.min(0),w.max(0)
        P=pts(A); P=P[((P>lo)&(P<hi)).all(1)]; r=[(T.find_nearest(Vector(p))[3],p) for p in P if ins(T,Vector(p))]
        if not r: print(A.name[:34],'в',B.name[:34],'—'); continue
        q=np.array([x[1] for x in r]); q=np.c_[q[:,0],q[:,2],-q[:,1]]; m=max(r,key=lambda x:x[0]); 
        print(A.name[:34],'в',B.name[:34],len(r),'глуб %.2f'%(m[0]*1e3),'габ',np.round(q.min(0),4),np.round(q.max(0),4),'макс',np.round((m[1][0],m[1][2],-m[1][1]),4))
