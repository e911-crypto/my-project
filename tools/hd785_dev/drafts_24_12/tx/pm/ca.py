import bpy, os
R=os.environ["R"]; bpy.ops.wm.read_factory_settings(use_empty=True); c=bpy.data.collections.new("cooling"); bpy.context.scene.collection.children.link(c)
import mlib, hd785_chargeair as CA; CA.build_machine(c,mlib.std_mats()); print("наддув",len(c.objects),sorted({o.name.split("@")[-1][:12] for o in c.objects})); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/pm/ca.blend",compress=True)
