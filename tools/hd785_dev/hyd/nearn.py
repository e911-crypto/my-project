import bpy,sys,re
# nearn.py scene.blend out.blend x0 x1 y0 y1 z0 z1 [exclude] : соседи по вершинной рамке сцены (мм не нужны), без манифеста
a=sys.argv; bx=[float(v) for v in a[3:9]]; ex=re.compile(a[9]) if len(a)>9 else None
bpy.ops.wm.open_mainfile(filepath=a[1]); keep=[]
for o in bpy.data.objects:
    if o.type!='MESH' or (ex and ex.search(o.name)): continue
    c=[o.matrix_world@__import__('mathutils').Vector(v) for v in o.bound_box]
    X=[v.x for v in c];Y=[v.z for v in c];Z=[-v.y for v in c]
    if min(X)<bx[1] and max(X)>bx[0] and min(Y)<bx[3] and max(Y)>bx[2] and min(Z)<bx[5] and max(Z)>bx[4]: keep.append(o)
print('KEEP',len(keep),sum(len(o.data.vertices) for o in keep)); ks=set(o.name for o in keep)
for o in list(bpy.data.objects):
    if o.name not in ks: bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
for o in keep:
    if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
    if o.parent:
        m=o.matrix_world.copy(); o.parent=None; o.matrix_world=m
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=a[2],compress=False); print('OK')
