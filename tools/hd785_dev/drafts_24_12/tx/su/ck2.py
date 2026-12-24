import bpy,os
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/su/su_t.blend"); bpy.context.preferences.filepaths.save_version=0
c=bpy.data.collections["neigh"]; old=[o for o in c.objects if o.name.startswith("pto_pump_sh")]; n=len(old); bpy.data.batch_remove(old)
with bpy.data.libraries.load(R+"/tx/pm/pm_sh.blend") as (a,b): b.objects=[x for x in a.objects if x.startswith("pto_pump_sh")]
for o in b.objects: c.objects.link(o)
print("насос sh:",n,"→",len(b.objects)); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/su/su_t.blend",compress=True)
