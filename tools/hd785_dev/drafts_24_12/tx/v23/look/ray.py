import bpy,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
f,low=sys.argv[1],sys.argv[2]; bpy.ops.wm.open_mainfile(filepath=f); bpy.context.view_layer.update()
# область: машина x −1.75…−0.85, y 2.55…3.25, z 3.9…5.3  → Blender x, −z, y
C=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not len(o.data.polygons) or (o.users_collection and o.users_collection[0].name in('wheel_front','wheel_outer','wheel_inner')): continue
    b=[o.matrix_world@Vector(q) for q in o.bound_box]; lo=[min(v[i] for v in b) for i in range(3)]; hi=[max(v[i] for v in b) for i in range(3)]
    if hi[0]>-1.8 and lo[0]<-.8 and hi[2]>2.5 and lo[2]<3.3 and hi[1]>-5.4 and lo[1]<-3.6: C.append(o)
T=[]
for o in C:
    me=o.data; T.append((o.name,BVHTree.FromPolygons([o.matrix_world@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons]) if len(me.polygons)<200000 else None,len(me.polygons)))
print(f.split('/')[-1],'кандидатов',len(T))
names={}
for z in np.arange(3.20,2.60,-.04):
    row=[]
    for x in np.arange(-1.65,-.85,.05):
        best=(1e9,'-')
        for n,t,k in T:
            if t is None: continue
            h=t.ray_cast(Vector((x,-6.5,z)),Vector((0,1,0)),6)
            if h[0] is not None and h[3]<best[0]: best=(h[3],n)
        names.setdefault(best[1],chr(65+len(names)) if len(names)<26 else chr(71+len(names))); row.append(names[best[1]])
    print('%.2f'%z,''.join(row))
for n,c in names.items(): print(c,n,[k for m,t,k in T if m==n], next((o.data.name for o in C if o.name==n),''))
