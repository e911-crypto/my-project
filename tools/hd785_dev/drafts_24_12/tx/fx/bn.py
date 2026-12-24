import bpy,os
R=os.environ["R"]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for f,cn in ((R+"/frame_b15/frame_v3b.blend","chassis"),(R+"/tx/pm/bush.blend","chassis"),(R+"/tx/fx/gd.blend","guards"),(R+"/tx/fx/rs.blend","cooling"),(R+"/tx/fx/st.blend","stairway"),(R+"/tx/fx/dk.blend","deck"),(R+"/tx/fx/cw.blend","cowl")):
    with bpy.data.libraries.load(f) as (a,b): b.objects=list(a.objects)
    c=bpy.data.collections.get(cn) or bpy.data.collections.new(cn)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    n=0
    for o in b.objects:
        if o and o.type=="MESH" and not o.name.startswith("Cube") and not (f.endswith("dk.blend") and o.name.startswith("guard@561-84-8B320")): c.objects.link(o); n+=1
    print("ИТОГ",os.path.basename(f),n)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/fx/bn.blend",compress=False)
