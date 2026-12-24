import bpy,os
R=os.environ["R"]; bpy.context.preferences.filepaths.save_version=0
with bpy.data.libraries.load(R+"/tx/pm/shf.blend") as (a,b): b.collections=["hyd_sh_filter"]
bpy.context.scene.collection.children.link(b.collections[0]); print("фильтры",len(b.collections[0].objects)); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/dv/shf1.blend",compress=True)
