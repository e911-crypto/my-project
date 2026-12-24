import bpy,os
R=os.environ["R"]
bpy.context.preferences.filepaths.save_version=0
for f,cs in ((R+"/tx/dv/dv.blend",("hyd_demand",)),(R+"/tx/dv/tk.blend",("tank",)),(R+"/tx/pm/shf.blend",("hyd_sh_filter","frame")),(R+"/tx/su/su.blend",("hyd_suction",)),(R+"/tx/pm/pm_sh.blend",None)):
    with bpy.data.libraries.load(f) as (a,b): b.collections=[c for c in a.collections if (cs and c in cs) or (not cs and "sh" in c)]
    for c in b.collections: bpy.context.scene.collection.children.link(c); print(c.name,len(c.objects))
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/dv/t.blend",compress=False)
