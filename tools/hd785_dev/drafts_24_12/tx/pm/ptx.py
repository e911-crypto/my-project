# all6.blend (оси агрегата) -> power_tx в осях машины, без насосов и валов
import bpy, os, re, collections, numpy as np
from mathutils import Vector
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/all6.blend"); bpy.context.view_layer.update()
import hd785_tx_mount as MN; T=MN.to_machine(); O=[o for o in bpy.data.objects if o.type=="MESH"]; W={o:T@o.matrix_world for o in O}
c=bpy.data.collections.new("power_tx"); bpy.context.scene.collection.children.link(c)
for o in O:
    for k in list(o.users_collection): k.objects.unlink(o)
    o.parent=None; c.objects.link(o); o.matrix_world=W[o]; o["coll"]="power_tx"
for k in [k for k in bpy.data.collections if k is not c]: bpy.data.collections.remove(k)
bpy.context.view_layer.update(); P=np.array([(o.matrix_world@Vector(q))[:] for o in O for q in o.bound_box]); print("деталей",len(O),"габарит",P.min(0).round(3),P.max(0).round(3),"масса %.0f"%sum(float(o.get("mass",0) or 0) for o in O))
f=collections.Counter(re.sub(r"\.\d{3}$","",o.name).split("@")[-1] for o in O); print(dict(f)); print("без рисунка",[o.name for o in O if o.name.count("@")<2][:10])
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/pm/ptx.blend",compress=True)
