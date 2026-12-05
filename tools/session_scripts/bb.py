import sys, bpy
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for o in bpy.data.objects:
    if o.type == 'MESH' and any(k in o.name for k in a[1].split(",")):
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        g = [(min(c.x for c in cs), max(c.x for c in cs)), (min(c.z for c in cs), max(c.z for c in cs)), (-max(c.y for c in cs), -min(c.y for c in cs))]
        print("BB", o.name, [tuple(round(v, 2) for v in r) for r in g])
