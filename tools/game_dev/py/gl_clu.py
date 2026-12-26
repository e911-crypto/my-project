import bpy, sys, numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1])
L=[]
for o in bpy.context.scene.objects:
    if o.type!="MESH": continue
    P=[o.matrix_world@Vector(c) for c in o.bound_box]; mn=np.min(P,0); mx=np.max(P,0); L.append((o.name,mn,mx,len(o.data.polygons),o.data.materials[0].name if o.data.materials else ""))
# связные группы по перекрытию рамок (запас 25)
n=len(L); par=list(range(n))
def f(i):
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
mn=np.array([l[1] for l in L])-12; mx=np.array([l[2] for l in L])+12
for i in range(n):
    q=np.where((mn[i]<=mx).all(1)&(mx[i]>=mn).all(1))[0]
    for j in q: par[f(i)]=f(j)
G={}
for i in range(n): G.setdefault(f(i),[]).append(i)
for k,g in sorted(G.items(),key=lambda q:-len(q[1]))[:14]:
    a=np.min([L[i][1] for i in g],0); b=np.max([L[i][2] for i in g],0); print(len(g),"деталей",sum(L[i][3] for i in g),"граней",a.round(0),b.round(0),L[g[0]][0])
