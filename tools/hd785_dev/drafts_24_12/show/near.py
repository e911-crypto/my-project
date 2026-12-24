"""Лёгкая сцена соседей: <show> <out> <x0,x1,y0,y1,z0,z1 машины> [коллекции, которые не брать]"""
import bpy,sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); b=[float(v) for v in sys.argv[3].split(',')]; skip=set(sys.argv[4].split(',')) if len(sys.argv)>4 else set(); L=[]
for o in bpy.data.objects:
    if o.type!='MESH': L.append(o); continue
    v=[o.matrix_world@Vector(q) for q in o.bound_box]; x=[q.x for q in v]; y=[q.z for q in v]; z=[-q.y for q in v]
    if o.users_collection[0].name in skip or max(x)<b[0] or min(x)>b[1] or max(y)<b[2] or min(y)>b[3] or max(z)<b[4] or min(z)>b[5]: L.append(o)
bpy.data.batch_remove(L); bpy.data.batch_remove([m for m in bpy.data.meshes if not m.users]); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2]); print('ОСТАЛОСЬ',len(bpy.data.objects))
