"""Оси трубок и ближайшие расстояния: ctr.py <blend> <regex A> <regex B> — для каждой пары минимальное расстояние вершин A до поверхности B со знаком и место (мм, x y z)."""
import bpy,sys,re,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); A=re.compile(sys.argv[2]); B=re.compile(sys.argv[3])
def W(o): m=np.array(o.matrix_world); v=np.array([v.co[:] for v in o.data.vertices]); return v@m[:3,:3].T+m[:3,3]
T=[(o.name,W(o),[p.vertices[:] for p in o.data.polygons]) for o in bpy.data.objects if o.type=="MESH" and B.search(o.name)]
for o in bpy.data.objects:
    if o.type!="MESH" or not A.search(o.name): continue
    v=W(o); e=np.array([x.vertices[:] for x in o.data.edges]); l=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1); X=[v]
    for (a,b),q in zip(e[l>.003],l[l>.003]): t=np.linspace(0,1,int(q/.002)+2)[1:-1,None]; X.append(v[a]*(1-t)+v[b]*t)
    v=np.concatenate(X)
    for n,w,f in T:
        if n==o.name or (v.min(0)>w.max(0)+.004).any() or (v.max(0)<w.min(0)-.004).any(): continue
        t=BVHTree.FromPolygons(w.tolist(),f); d=[]
        q=v[((v>w.min(0)-.006)&(v<w.max(0)+.006)).all(1)]
        for p in q:
            h=t.find_nearest(Vector(p),.02)
            if h[0] is not None: s=(Vector(p)-h[0]).dot(h[1]); d.append((h[3]*(1 if s>=0 else -1),*p))
        if d:
            d=np.array(d)*1e3; k=d[d[:,0]<1.0]
            if len(k): a=k[k[:,0].argmin()]; print(">> %-34s %-34s %6.2f  x%.0f…%.0f y%.0f…%.0f z%.0f…%.0f"%(o.name[:34],n[:34],a[0],k[:,1].min(),k[:,1].max(),k[:,3].min(),k[:,3].max(),-k[:,2].max(),-k[:,2].min()))
