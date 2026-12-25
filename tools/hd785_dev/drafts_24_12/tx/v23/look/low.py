import bpy,os,sys,numpy as np
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); L=[]
for o in bpy.data.objects:
    if o.type=='MESH' and len(o.data.polygons):
        b=np.array([(o.matrix_world@Vector(c))[:] for c in o.bound_box]); L.append((o.name,o.users_collection[0].name,b.min(0).round(2),b.max(0).round(2)))
print('низ'); [print('  ',*q) for q in sorted(L,key=lambda q:q[2][2])[:14]]
print('x+'); [print('  ',*q) for q in sorted(L,key=lambda q:-q[3][0])[:6]]
print('x-'); [print('  ',*q) for q in sorted(L,key=lambda q:q[2][0])[:4]]
print('зад'); [print('  ',*q) for q in sorted(L,key=lambda q:-q[3][1])[:10]]
