"""mount.py вход выход узел regex — заменить в сцене детали с теми же именами (без хвоста .00N, рисунок не сравнивается) сеткой и местом из узла"""
import bpy,sys,re
src,dst,unit,rx=sys.argv[1:5]; bpy.ops.wm.open_mainfile(filepath=src); rx=re.compile(rx)
with bpy.data.libraries.load(unit) as (s,d): d.objects=[n for n in s.objects if rx.search(n)]
from mathutils import Vector
import os
def cen(o): m=o.matrix_world if o.users_collection else o.matrix_basis; return sum((m@Vector(c) for c in o.bound_box),Vector())/8
def near(A,B):
    B=list(B); out=[]
    for a in A: b=min(B,key=lambda q:(cen(q)-cen(a)).length); B.remove(b); out.append(b)
    if B: print('  нет пары в сцене:',[b.name for b in B])
    return out
key=lambda n: '@'.join(n.split('@')[:2]); new={}
for o in d.objects: new.setdefault(key(o.name),[]).append(o)
old={}
for o in list(bpy.data.objects):
    if o.type=='MESH' and rx.search(o.name) and o not in d.objects: old.setdefault(key(o.name),[]).append(o)
assert sorted(old)==sorted(new),(sorted(old),sorted(new)); mat={m.name:m for m in bpy.data.materials}
for k in old:
    A=sorted(old[k],key=lambda o:o.name); B=new[k]; assert len(A)<=len(B),(k,len(A),len(B)); B=near(A,B)
    for a,b in zip(A,B):
        ms=[m for m in a.data.materials]; a.data=b.data
        if len(ms)==len(b.data.materials):
            for i,m in enumerate(ms): a.data.materials[i]=m
        a.matrix_world=b.matrix_basis.copy()
        for p in ('mass',):
            if p in b: a[p]=b[p]
    print(k,len(A))
for o in d.objects: bpy.data.objects.remove(o)
bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=dst); print('готово')
