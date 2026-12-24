import bpy,os,sys
R=os.environ["R"]; sys.path.insert(0,'/home/user/my-project/tools/hd785_dev/show')
bpy.ops.wm.open_mainfile(filepath=R+'/tx/fnd/near.blend')
for f,cs in (("tx/fnd/fnd.blend",("guards","deck")),("tx/dv/tk.blend",("tank",)),("tx/hcp/pipes.blend",("hyd_cooler_pipes",))):
    with bpy.data.libraries.load(R+"/"+f) as (a,b): b.collections=[c for c in a.collections if c in cs]
    for c in b.collections: bpy.context.scene.collection.children.link(c); print(c.name,len(c.objects))
bpy.context.view_layer.update(); import patch_fender_tab as P; P.patch(P.frame())
bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/fnd/st.blend",compress=False)
