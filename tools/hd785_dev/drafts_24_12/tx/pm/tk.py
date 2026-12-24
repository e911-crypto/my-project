import bpy, os, re, numpy as np
from mathutils import Vector
R=os.environ["R"]
def box(o): P=np.array([(o.matrix_world@Vector(q))[:] for q in o.bound_box]); return P.min(0).round(3),P.max(0).round(3)
bpy.ops.wm.open_mainfile(filepath=R+"/show/show_v12.blend"); bpy.context.view_layer.update()
for o in bpy.data.objects:
    if re.search(r"@(H0100-011001B|D0100-016001A|H0100-011007)",o.name) and o.type=="MESH" and max(o.dimensions)>0.25: print("v12",o.name[:60],o.users_collection[0].name,*box(o))
bpy.ops.wm.open_mainfile(filepath="assets_src/hd785_scene/wip/hydraulics.blend"); bpy.context.view_layer.update()
for o in bpy.data.objects:
    if re.search(r"@(H0100-011001B|D0100-016001A)",o.name) and o.type=="MESH" and max(o.dimensions)>0.4: print("wip",o.name[:60],*box(o))
