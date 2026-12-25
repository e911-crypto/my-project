"""Какие детали обращены изнанкой наружу: лучи с 8 сторон по сцене с именами деталей."""
import bpy,sys,os,numpy as np,collections,re,time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ['R']; bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update(); V=[];F=[];O=[];b=0;NM=[]; low='low' in sys.argv
W={o.name for c in bpy.data.collections if c.name.startswith('wheel_') for o in c.objects}
for o in bpy.data.objects:
    if o.type!='MESH' or not len(o.data.polygons) or o.name in W or str(o.get('grp','')).startswith('wheel_'): continue
    me=o.data
    if any(m and 'glass' in m.name.lower() for m in me.materials): continue
    me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',T); v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); M=np.array(o.matrix_world); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; T=T.reshape(-1,3)
    if np.linalg.det(M[:3,:3])<0: T=T[:,::-1]
    V.append(v); F.append(T+b); b+=len(v); O.append(np.full(len(T),len(NM))); NM.append(o.name)
V=np.concatenate(V); F=np.concatenate(F); O=np.concatenate(O); t=BVHTree.FromPolygons(V.tolist(),F.tolist()); N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); rng=np.random.default_rng(3); C=collections.Counter(); n=0; far=0
for d in ((0,1,-.1),(0,-1,-.1),(-1,0,-.08),(1,0,-.08),(-.75,1,-.27),(.75,-1,-.27),(0,0.01,-1),(0,0.01,1),(.75,1,-.27),(-.75,-1,-.27)):
    d=Vector(d).normalized(); x=d.cross(Vector((0,0,1)) if abs(d.z)<.9 else Vector((0,1,0))).normalized(); y=x.cross(d); dn=np.array(d)
    A=rng.uniform(-6,6,(24000,2))
    for u,w in A:
        h=t.ray_cast(Vector((0,-.5,2.6))+x*float(u)+y*float(w)-d*15,d)
        if h[0] is None: continue
        n+=1
        if N[h[2]]@dn>0: far+=1; C[re.sub(r'\.\d+$','',NM[O[h[2]]])]+=1
print(sys.argv[1].split('/')[-1],'лучей',n,'в изнанку',far,'%.2f %%'%(100*far/n)); print('\n'.join('%4d %s'%(k,m) for m,k in C.most_common(45)))
