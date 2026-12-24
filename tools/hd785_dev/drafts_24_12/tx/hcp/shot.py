import bpy,os
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/hcp/st.blend"); sc=bpy.context.scene
for o in list(bpy.data.objects):
    if o.type!="MESH": continue
    if "fender_flap" in o.name or o.name.startswith("Cube"): bpy.data.objects.remove(o); continue
    c=o.users_collection[0].name; tgt={"tank":"chassis","near":o.get("unit") or "chassis"}.get(c,c)
    C=bpy.data.collections.get(tgt)
    if C is None: C=bpy.data.collections.new(tgt); sc.collection.children.link(C)
    if c!=tgt: bpy.data.collections[c].objects.unlink(o); C.objects.link(o)
print({c.name:len(c.objects) for c in bpy.data.collections}); bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/hcp/shot.blend",compress=False)
