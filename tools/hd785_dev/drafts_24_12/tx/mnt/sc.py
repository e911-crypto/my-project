# агрегат в новой позе, опоры и новые кронштейны рамы — против всей сцены самосвала (прежние КПП, кронштейны и рама исключены)
import bpy, os, re, hd785_tx_mount as MN
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/show/show_v11.blend"); T=MN.to_machine()
kill=[o for o in bpy.data.objects if any(c.name=="power_tx" for c in o.users_collection) or "J3100-118002" in o.name or "frame_tx_bracket" in o.name]; print("убрано",len(kill)); bpy.data.batch_remove(kill)
def app(f,name,mv,only=None):
    with bpy.data.libraries.load(f,link=False) as (a,b): b.objects=[n for n in a.objects if not only or only(n)]
    c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    for o in b.objects:
        if o.type=="MESH": c.objects.link(o)
    bpy.context.view_layer.update()
    if mv:
        for o in c.objects: o.matrix_world=T@o.matrix_world
    print(name,len(c.objects))
app(R+"/tx/mnt/br.blend","n_fb",False); app(R+"/tx/mnt/mt.blend","n_mt",False); app(R+"/tx/case/all3.blend","n_unit",True); app(R+"/tx/tc/tc.blend","n_tc",True); app(R+"/tx/tc/valve.blend","n_valve",True)
bpy.context.view_layer.update()
import numpy as np
from mathutils import Vector
LO,HI=np.array([-1.05,-1.95,0.85]),np.array([1.05,0.55,2.35]); far=[]
for o in list(bpy.data.objects):
    if o.type!="MESH": far.append(o); continue
    if any(c.name.startswith("n_") for c in o.users_collection): continue
    B=np.array([o.matrix_world@Vector(q) for q in o.bound_box])
    if (B.max(0)<LO).any() or (B.min(0)>HI).any(): far.append(o)
print("далеко от коробки:",len(far),"осталось",len(bpy.data.objects)-len(far)); bpy.data.batch_remove(far); bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/mnt/sc.blend",compress=False)
print("группы:",",".join(c.name for c in bpy.data.collections if not c.name.startswith("n_") and c.name!="power_tx"))
