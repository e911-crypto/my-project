import bpy, os
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/fx/cw.blend")
bpy.data.batch_remove([o for o in bpy.data.objects if "M3110-028001" not in o.name])
for c in list(bpy.data.collections):
    if not c.objects: bpy.data.collections.remove(c)
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/fx/cwo.blend",compress=True); print("ЗАП",len(bpy.data.objects),[c.name for c in bpy.data.collections])
