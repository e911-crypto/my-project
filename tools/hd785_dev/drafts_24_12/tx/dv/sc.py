# сцена для крупного плана: новые узлы гидравлики на раме, без куба
import bpy,os
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/dv/t.blend"); bpy.context.preferences.filepaths.save_version=0
for o in list(bpy.data.objects):
    if o.name.startswith("Cube") or o.type in ("LIGHT","CAMERA"): bpy.data.objects.remove(o,do_unlink=True)
import collections
print("МАТ",collections.Counter((c.name,(o.data.materials[0].name if o.data.materials and o.data.materials[0] else "-")) for c in bpy.data.collections for o in c.objects if o.type=="MESH").most_common(24))
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/dv/sc.blend")
