"""zov.py файл regexA [regexB] — пересечения A × B по треугольникам внутри зон; глубина — по вершинам пересёкшихся треугольников с обеих сторон."""
import bpy,sys,re,time,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
t0=time.time(); bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); RA=re.compile(sys.argv[2]); RB=re.compile(sys.argv[3] if len(sys.argv)>3 else '.')
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','hd785_dev','show','cut_zones.py')).read(); exec('\n'.join(l for l in src.splitlines() if l.startswith('Z')).split('; w=')[0])
def load(o):
    me=o.data; m=np.array(o.matrix_world); V=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',V); V=V.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3); P=np.c_[V[:,0],V[:,2],-V[:,1]].astype(np.float32); ok=np.zeros(len(T),bool); lo=P[T].min(1); hi=P[T].max(1)
    for z in Z: ok|=((lo<=z[3:])&(hi>=z[:3])).all(1)
    T=T[ok]
    if not len(T): return None
    u,i=np.unique(T,return_inverse=True); P=P[u]; T=i.reshape(-1,3)
    if np.linalg.det(m[:3,:3])<0: T=T[:,::-1]
    return P,T,P.min(0),P.max(0)
S={}; 
for o in bpy.data.objects:
    if o.type=='MESH' and len(o.data.polygons) and not (o.get('hide') is True):
        q=load(o)
        if q: S[o.name]=q
print('деталей',len(S),'треугольников',sum(len(q[1]) for q in S.values()),'%.0f с'%(time.time()-t0)); TR={}
def tree(n):
    if n not in TR: TR[n]=BVHTree.FromPolygons(S[n][0].tolist(),S[n][1].tolist(),all_triangles=True)
    return TR[n]
def dep(a,b,tri):
    P,T=S[a][:2]; vs=np.unique(T[tri]); 
    if len(vs)>1500: vs=vs[np.random.default_rng(0).choice(len(vs),1500,False)]
    t=tree(b); d=0; k=0; w=None
    for v in vs:
        p=Vector(P[v].tolist()); c,n,_,r=t.find_nearest(p)
        if c is not None and r<.06 and (p-c).dot(n)<0: k+=1; w=P[v] if r>d else w; d=max(d,r)
    return d,k,w
A=[n for n in S if RA.search(n)]; out=[]; done=set()
for a in A:
    for b in S:
        if a==b or not RB.search(b) or (b,a) in done or not ((S[a][2]<=S[b][3]).all() and (S[a][3]>=S[b][2]).all()): continue
        done.add((a,b)); L=tree(a).overlap(tree(b))
        if not L: continue
        L=np.array(L); d1,k1,w1=dep(a,b,np.unique(L[:,0])); d2,k2,w2=dep(b,a,np.unique(L[:,1])); d=max(d1,d2)
        w=w1 if d1>=d2 else w2; out.append((d*1e3,k1+k2,a,b,"(%.3f; %.3f; %.3f)"%tuple(w) if w is not None else ""))
out.sort(reverse=True); print('пар с пересечением',len(out),'%.0f с'%(time.time()-t0))
for d,k,a,b,w in out:
    if d>=.3: print('%6.2f мм %5d | %s × %s %s'%(d,k,a,b,w))
