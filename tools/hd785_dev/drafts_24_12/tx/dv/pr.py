# подготовка к установке: бак со сверлёным портом, поддон КПП в осях машины, втулки
import bpy,os,math,collections
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/dv/tk.blend"); bpy.context.preferences.filepaths.save_version=0
import hd785_hyd_suction as H
from scene_drill import mach, drilled
tk=[o for o in bpy.data.objects if o.name.startswith("hydtank@561-84-8A561")]; assert len(tk)==1; tk=tk[0]
P,holes=H.tank_pad_and_holes(); TH=[(mach(p),mach(a),r,H.T_WALL+0.004) for p,a,r,_ in holes]
drilled(tk,TH,"hyd_su_port",math.pi*sum(h[2]**2 for h in TH)*H.T_WALL*1e6)
for o in bpy.data.collections["tank"].objects: o["coll"]="chassis"
with bpy.data.libraries.load(R+"/tx/su/su_t.blend") as (a,b): b.collections=[c for c in a.collections if c=="pan"]
c=b.collections[0]; bpy.context.scene.collection.children.link(c); bpy.context.view_layer.update()
import numpy as np
V=np.array([(o.matrix_world@v.co)[:] for o in c.objects for v in list(o.data.vertices)[::50]]); print("поддон",len(c.objects),V.min(0).round(3),V.max(0).round(3), collections.Counter(o.name.split("@")[-1][:12] for o in c.objects))
for o in c.objects: o["coll"]="power_tx"
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/dv/p13.blend",compress=True)
