# опоры двигателя B0100-001001 -> mnt.blend (группа chassis)
import bpy, os
R=os.environ["R"]; bpy.ops.wm.read_factory_settings(use_empty=True); c=bpy.data.collections.new("chassis"); bpy.context.scene.collection.children.link(c)
import mlib, hd785_mounts as H; H.build_engine_mounts(c,mlib.std_mats()); print("опоры двигателя",len(c.objects),sorted({o.name.split("@")[-1][:12] for o in c.objects})); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/pm/mnt.blend",compress=True)
