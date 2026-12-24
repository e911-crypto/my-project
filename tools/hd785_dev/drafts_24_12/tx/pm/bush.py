# 6 втулок рулевой коробки (нет в файле рамы) — отдельным файлом из v11; заодно «ниже земли» в v11
import bpy, os, re
from mathutils import Vector
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/show/show_v11.blend"); bpy.context.view_layer.update()
print("ниже земли в v11:",sum(o.type=="MESH" and min((o.matrix_world@Vector(q)).z for q in o.bound_box)<-0.05 for o in bpy.data.objects))
K=[o for o in bpy.data.collections["chassis"].objects if re.match(r"bushing@561-40-(61330|41120)@J3100-118001",o.name)]; print("втулок",len(K),[o.name for o in K])
W={o:o.matrix_world.copy() for o in K}; bpy.data.batch_remove([o for o in bpy.data.objects if o not in K])
for o in K: o.parent=None; o.matrix_world=W[o]
bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/pm/bush.blend",compress=True)
