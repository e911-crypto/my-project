import bpy,os,time
import mlib; M=mlib.std_mats(); import hd785_tanks as T
t=time.time(); c=bpy.data.collections.new("tank"); bpy.context.scene.collection.children.link(c); T.build_hyd_tank(c,M); bpy.context.view_layer.update()
print("бак деталей",len(c.objects),"%.0f с"%(time.time()-t)); bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/dv/tk.blend",compress=True)
