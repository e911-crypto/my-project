"""Датчик R.H. с кабелем и клипса — только эти детали: рёбра, длина, зазоры до соседей (near.npz), точки для наложения."""
import bpy,bmesh,os,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import hd785_strut as ST, hd785_susp_front as F
from mathutils import Matrix
K=ST.Kit(); ST.sensor_parts(K); print('длина кабеля R.H. %.0f мм'%ST.LEN['R'])
s=F.SIDE['R']; W=F._strut_matrix('R',False)@Matrix.Translation(Vector(F.B(s['sx']*F.RX,F.YK_S,F.FZ)))
Z=np.load(os.environ['R']+'/tx/fnd/near.npz'); nm=[str(n) for n in Z['names']]; new={}
for d in K.L:
    if d.get('side','R')!='R': continue
    V=[];T=[];bad=0;vol=0
    for b,_ in d['G']:
        b.normal_update(); bad+=sum(len(e.link_faces)!=2 for e in b.edges); vol+=b.calc_volume(signed=True); b.verts.index_update(); n=len(V); V+=[W@v.co for v in b.verts]; T+=[[v.index+n for v in f.verts] for f in b.faces]
    P=np.array([(v.x,v.z,-v.y) for v in V]); new[d['fig']+' '+d['tag']+' '+d['pn']]=(P,T); print('%-14s %-8s %s рёбер≠2: %d объём %.2f см³'%(d['fig'],d['tag'],d['pn'],bad,vol*1e6),np.round(P.min(0),3),np.round(P.max(0),3))
B={k:BVHTree.FromPolygons(P.tolist(),T) for k,(P,T) in new.items()}
for i,n in enumerate(nm):
    v,t=Z['v%d'%i],Z['t%d'%i]
    if 'sensor@7861-93-1620' in n or 'oring@07000-51009' in n or 'oring@07002-51823' in n: continue
    for k,(P,T) in new.items():
        lo,hi=P.min(0)-.02,P.max(0)+.02; ok=((v[t].max(1)>lo)&(v[t].min(1)<hi)).all(1)
        if not ok.any(): continue
        q=v[t[ok]].reshape(-1,3); tr=BVHTree.FromPolygons(q.tolist(),np.arange(len(q)).reshape(-1,3).tolist()); ov=len(B[k].overlap(tr)); dm=min((tr.find_nearest(p,.02)[3] or 9) for p in P.tolist())
        if ov or dm<.02: print('  %-40s × %-46s зазор %.1f мм%s'%(k[:40],n[:46],dm*1e3,'  ПЕРЕСЕЧЕНИЕ %d'%ov if ov else ''))
np.savez(os.environ['R']+'/tx/clip/new.npz',**{k:P for k,(P,T) in new.items()})
import cv2; sys.path.insert(0,'tools/hd785_dev/frame'); import isofit as I
a=cv2.imread(os.environ['S']+'/cat/fig_346.png'); u0,u1,v0,v1,k=255,385,405,505,9; im=cv2.resize(a[v0:v1,u0:u1],None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); w=(1.77981417,-186.66367572,-469.59601182)
for (n,(P,T)),c in zip(new.items(),((0,0,255),(0,160,0),(0,160,0),(255,80,0),(255,0,200),(255,0,0))):
    q=np.asarray(I.proj(P))*w[0]+np.array(w[1:]); 
    for f in T: cv2.polylines(im,[(((q[f]-[u0,v0]+.5)*k)).astype(int).reshape(-1,1,2)],True,c,1) if len(f)<8 else None
cv2.imwrite(os.environ['S']+'/cat/clipR.png',im)
