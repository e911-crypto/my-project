"""python3 light.py <имя> модуль:функция[,…] — лёгкий стенд под пределом 1,2 ГБ: сборка, незамкнутые сетки, счёт по реестру, npz. Без соседей."""
import _guard;_guard.cap()
import sys,re,json,time,collections;sys.path.insert(0,'/home/user/my-project/tools/blender')
import bpy,bmesh,mlib,importlib;M=mlib.std_mats()
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
C=bpy.data.collections.new('t');bpy.context.scene.collection.children.link(C);t=time.time()
import hd785_eng_lib as L
for sp in sys.argv[2].split(','):
    m,f=sp.split(':'); getattr(importlib.import_module(m),f)(C,M); L.purge(); print(sp,len(C.objects),'%.0f c'%(time.time()-t),flush=True)
from eq import *
bad=0
for o in C.objects:
    b=bmesh.new();b.from_mesh(o.data);nm=sum(not e.is_manifold for e in b.edges);b.free()
    if nm or o['mass']<=0: print('OPEN',o.name,nm,round(o['mass'],4));bad+=1
save_npz('out_%s.npz'%sys.argv[1],[bl_vt(o) for o in C.objects])
R={f['no']:f for f in json.load(open('/home/user/my-project/data/hd785_registry.json'))['figs']};cnt=collections.Counter()
for o in C.objects:
    p=re.sub(r'\.\d+$','',o.name).split('@');cnt[(p[2],p[1])]+=1
for fig in sorted({k[0] for k in cnt}):
    need=collections.Counter()
    for q in R[fig]['pos']: need[q[1]]+=q[3]
    have={k[1]:c for k,c in cnt.items() if k[0]==fig}
    print('СЧЁТ',fig,sum(have.get(p,0)>=need[p] for p in need),'из',len(need),'| расхождения (номер, надо, есть):',[(p,need.get(p,0),have.get(p,0)) for p in sorted(set(need)|set(have)) if need.get(p,0)!=have.get(p,0)])
print('деталей',len(C.objects),'незамкнутых',bad)
