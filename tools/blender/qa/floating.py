"""Висящие детали сборки: связность по касанию (допуск 4 мм, BVH). Запуск: python3 tools/blender/qa/floating.py <сцена.blend>
Коллекции берутся chassis, front_brakes_L/R, blk (двигатель), power_tx и power_shafts (ГТР, КПП, валы — если есть), wheels (обод, гайки, шпильки, вентиль); в конце — число компонентов связности
и состав каждого. Одна компонента = нет висящих деталей. Проверка по сцене из tools/blender (сборка шасси)."""
import bpy, sys, bmesh, collections, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
objs=[o for o in bpy.data.collections['chassis'].objects if o.type=='MESH']
for cn in ('front_brakes_L','front_brakes_R','blk','power_tx','power_shafts'):
    if cn in bpy.data.collections:
        objs+=[o for o in bpy.data.collections[cn].objects if o.type=='MESH']
objs+= [o for o in bpy.data.collections['wheels'].objects if o.type=='MESH' and o.name.startswith(('wheel_rim','wheel_nut','wheel_stud','wheel_valve'))]
import os
if os.environ.get("COLLS"):     # новый узел в собранной сцене: только рама + перечисленные коллекции (COLLS=deck,front_support)
    objs=[o for o in bpy.data.collections['chassis'].objects if o.name.startswith('frame_weldment')]
    for cn in os.environ["COLLS"].split(','):
        objs+=[o for o in bpy.data.collections[cn].objects if o.type=='MESH']
N=len(objs); print("N",N,flush=True)
B=np.zeros((N,6))
for i,o in enumerate(objs):
    vs=np.array([list(o.matrix_world@Vector(c)) for c in o.bound_box]); B[i,:3]=vs.min(0); B[i,3:]=vs.max(0)
tol=0.004
par=list(range(N))
def find(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
T={}
def tree(i):
    if i not in T:
        o=objs[i]; bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); T[i]=(BVHTree.FromBMesh(bm),[v.co.copy() for v in bm.verts][::max(1,len(bm.verts)//250)]); bm.free()
    return T[i]
for i in range(N):
    lo=B[i,:3]-tol; hi=B[i,3:]+tol
    cand=np.where(np.all(B[:,:3]<=hi,axis=1)&np.all(B[:,3:]>=lo,axis=1))[0]
    cand=[j for j in cand if j>i]
    for j in cand:
        if find(i)==find(j): continue
        ta,va=tree(i); tb,vb=tree(j)
        ok=False
        for v in va:
            r=tb.find_nearest(v,tol)
            if r[0] is not None: ok=True;break
        if not ok:
            for v in vb:
                r=ta.find_nearest(v,tol)
                if r[0] is not None: ok=True;break
        if not ok and ta.overlap(tb): ok=True
        if ok: par[find(i)]=find(j)
comp=collections.defaultdict(list)
for i in range(N): comp[find(i)].append(i)
root=find([i for i,o in enumerate(objs) if o.name.startswith('frame_weldment')][0])
print("COMPONENTS",len(comp))
for r,m in sorted(comp.items(), key=lambda kv:-len(kv[1])):
    names=collections.Counter(objs[i].name.split('@')[0][:18]+'@'+(objs[i].name.split('@')[1][:12] if '@' in objs[i].name else '') for i in m)
    print("COMP",len(m),"ROOT" if r==root else "", dict(names.most_common(6)),flush=True)
