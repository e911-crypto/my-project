import bpy,sys
from mathutils import Vector
for f in sys.argv[1:]:
    bpy.ops.wm.open_mainfile(filepath=f); n={}
    for o in bpy.data.objects:
        if o.type=='MESH' and min((o.matrix_world@Vector(q)).z for q in o.bound_box)<-.05: n.setdefault(o.users_collection[0].name,[]).append(o.name)
    print(f.split('/')[-1],{k:len(v) for k,v in n.items()},sum(o.type=='MESH' for o in bpy.data.objects))
