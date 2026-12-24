# болты со свободным концом: у каждого болта/винта коллекций — есть ли металл (гайка, резьба) вокруг конца стержня; печать висящих
import bpy,sys,re,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
f=sys.argv[1]; cols=set(sys.argv[2].split(','))
bpy.ops.wm.open_mainfile(filepath=f); bpy.context.view_layer.update()
P=re.compile(r'@0?1(010|011|435|024)-|@0137\d|@01252-')
obs=[o for o in bpy.data.objects if o.type=='MESH' and len(o.data.polygons)]
B=[o for o in obs if o.users_collection[0].name in cols and P.search(o.name)]
def pts(o):
    v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); M=np.array(o.matrix_world); return v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
bb={o.name:(lambda p:(p.min(0),p.max(0)))(np.array([o.matrix_world@Vector(c) for c in o.bound_box])) for o in obs}
T={}
def tree(o):
    if o.name not in T: T[o.name]=BVHTree.FromPolygons([tuple(q) for q in pts(o)],[tuple(p.vertices) for p in o.data.polygons])
    return T[o.name]
bad=[]
for o in B:
    p=pts(o); c=p.mean(0); u,s,vt=np.linalg.svd(p-c,full_matrices=False); a=vt[0]; t=(p-c)@a; r=np.linalg.norm(p-c-np.outer(t,a),axis=1)
    lo,hi=t.min(),t.max(); L=hi-lo; e=L*0.12
    if r[t>hi-e].max()>r[t<lo+e].max(): a=-a; t=-t; lo,hi=-hi,-lo      # головка внизу t, конец — hi
    rs=np.percentile(r[t>hi-0.3*L],98); hits=0; n=0
    near=[q for q in obs if q is not o and (bb[q.name][0]<=bb[o.name][1]+.002).all() and (bb[q.name][1]>=bb[o.name][0]-.002).all() and not P.search(q.name)]
    ax=Vector(a); w=ax.orthogonal().normalized(); w2=ax.cross(w); tk=np.linspace(hi-0.55*L,hi-0.05*L,12); g=[]
    for k in tk:
        ok=0
        for j in range(6):
            d=w*np.cos(j*np.pi/3)+w2*np.sin(j*np.pi/3); q0=Vector(c+a*k)
            for q in near:
                h=tree(q).ray_cast(q0,d,rs*1.18+0.0006)
                if h[0] is not None and h[3]>rs*0.72: ok+=1; break
        g.append(ok>=4)
    eng=sum(g)/len(g)*0.5*L
    if eng<0.7*rs*2: bad.append((round(eng*1000,1),round(rs*2000,1),round(L*1000),o.name,o.users_collection[0].name,tuple(round(float(x),3) for x in (c[0]+a[0]*hi,c[2]+a[2]*hi,-(c[1]+a[1]*hi)))))
print('болтов',len(B),'без резьбы вокруг конца',len(bad))
for b in sorted(bad,key=lambda b:b[3]): print(*b)
