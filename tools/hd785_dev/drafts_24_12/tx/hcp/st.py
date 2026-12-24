import bpy,os,glob
R=os.environ["R"]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for f,cn in (("tx/hcp/near.blend","near"),("tx/dv/tk.blend","tank"),("tx/hcp/pipes.blend","hyd_cooler_pipes")):
    with bpy.data.libraries.load(R+"/"+f) as (a,b): b.collections=[c for c in a.collections if c==cn]
    for c in b.collections: bpy.context.scene.collection.children.link(c); print(cn,len(c.objects))
bpy.context.view_layer.update(); bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/hcp/st.blend",compress=False)
