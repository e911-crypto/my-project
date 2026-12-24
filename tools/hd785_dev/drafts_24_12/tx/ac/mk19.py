import bpy,os
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/ac/ac1.blend")
for f in ("/frame_b19/frame_v3.blend","/tx/xo/cro.blend","/tx/xo/ste.blend"):
    with bpy.data.libraries.load(R+f) as (a,b): b.collections=[c for c in a.collections]
    for c in b.collections: bpy.context.scene.collection.children.link(c); print("ГРУППА",c.name,len(c.objects))
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/ac/ac19.blend",compress=True)
