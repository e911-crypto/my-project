cd /home/user/my-project
python3 - <<'P'
import bpy,os
R=os.environ["R"]
bpy.ops.wm.open_mainfile(filepath=R+"/tx/ac/ac1.blend")
with bpy.data.libraries.load(R+"/frame_b17/frame_v3.blend") as (a,b): b.collections=[c for c in a.collections]; print(a.collections)
for c in b.collections: bpy.context.scene.collection.children.link(c); print(c.name,len(c.objects))
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/ac/ac17.blend",compress=True)
P
