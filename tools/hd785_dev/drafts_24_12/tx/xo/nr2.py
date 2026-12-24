import bpy,os,re
import numpy as np
R=os.environ["R"]
bpy.ops.wm.open_mainfile(filepath=R+"/tx/xo/xo2.blend")
OLD=re.compile(r"@(707-86-680[89]0|707-86-681[01]0|02782-1062[A8]|707-88-02401|707-88-03690|07283-32738|01597-01009|02896-51018|07002-52434)@H3410-03600[13]|01643-31032@H3410-03600[13]|frame_steer_cross|^frame_weldment")
want=["chassis","front_brakes_L","front_brakes_R","front_support","power_shafts"]
with bpy.data.libraries.load(R+"/show/show_v15.blend") as (a,b):
    b.collections=[c for c in a.collections if c in want]; pan=[n for n in a.objects if "6215-21-5210" in n]; b.objects=pan
bpy.context.view_layer.update(); near=bpy.data.collections.new("near"); lo,hi=np.array([-.85,-3.1,.85]),np.array([.85,-2.3,1.42]); n=0
L=[(o,c.name) for c in b.collections for o in c.objects]+[(o,"blk") for o in b.objects]
for o,cn in L:
    if o is None or o.type!="MESH" or not o.data.vertices or OLD.search(o.name): continue
    m=np.array(o.matrix_basis); q=np.array([v[:] for v in o.bound_box])@m[:3,:3].T+m[:3,3]
    if (q.max(0)>lo).all() and (q.min(0)<hi).all(): near.objects.link(o); n+=1
bpy.context.scene.collection.children.link(near)
for c in list(b.collections): bpy.data.collections.remove(c)
bpy.ops.outliner.orphans_purge(do_recursive=True); print("РЯДОМ",n,"из",len(L),flush=True); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/xo/xn.blend",compress=True)
