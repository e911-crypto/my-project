import bpy,os
R=os.environ["R"]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for f,c in (("/tx/fx/gd.blend","guards"),("/tx/fx/st.blend","stairway"),("/tx/fx/cw.blend","cowl"),("/frame_b18/frame_v3.blend","frame")):
    with bpy.data.libraries.load(R+f) as (a,b): b.collections=[c]
    k=b.collections[0]; bpy.context.scene.collection.children.link(k); print("КОЛЛ",k.name,len(k.objects))
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/fx/un18.blend",compress=True)
