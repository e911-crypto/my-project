import bpy,os
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/hcp/st.blend"); sc=bpy.context.scene
w=bpy.data.collections.new("wheels"); sc.collection.children.link(w); ch=bpy.data.collections.new("chassis"); sc.collection.children.link(ch); n=bpy.data.collections["near"]
for o in list(n.objects):
    if o.name.startswith("frame_weldment"): ch.objects.link(o); n.objects.unlink(o)
print([(c.name,len(c.objects)) for c in bpy.data.collections]); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/hcp/fl.blend",compress=False)
