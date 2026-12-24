# карданные валы по новой позе -> sf.blend; длины, углы, габарит
import bpy, os, math, inspect
bpy.ops.wm.read_factory_settings(use_empty=True); c=bpy.data.collections.new("power_shafts"); bpy.context.scene.collection.children.link(c)
import mlib, hd785_shafts as H
M=mlib.std_mats(); objs=[]
f=H._front(c,M,objs); r=H._rear(c,M,objs)
print("передний L %.4f (чертёж 0,3012); задний L %.4f (чертёж 0,898)"%(f,r)); bpy.context.view_layer.update()
import numpy as np
for o in objs:
    if any(k in o.name for k in ("yoke","tube","stub")): b=np.array([(o.matrix_world@__import__("mathutils").Vector(q))[:] for q in o.bound_box]); print(o.name[:60],b.min(0).round(3),b.max(0).round(3))
print("деталей",len(c.objects)); bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/sf/sf.blend",compress=True)
