import bpy,sys,os
import mlib; M=mlib.std_mats()
import hd785_hyd_lib as H, hd785_hyd_crossover as X
H.mats(M)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def col(n):
    c=bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); return c
c=col("hyd_crossover"); X.build_crossover(c,M); t=col("steer_tubes"); X.build_cyl_tubes(t,M)
bpy.context.view_layer.update()
from collections import Counter
for k in (c,t):
    print("КОЛЛ",k.name,len(k.objects),dict(Counter(o.name.split("@")[2].split(".")[0] for o in k.objects if o.name.count("@")>1)))
    P=[o.matrix_world@v.co for o in k.objects if o.type=="MESH" for v in o.data.vertices]
    print("  габарит X %.3f…%.3f  y %.3f…%.3f  z %.3f…%.3f"%(min(p.x for p in P),max(p.x for p in P),min(p.z for p in P),max(p.z for p in P),min(-p.y for p in P),max(-p.y for p in P)))
with bpy.data.libraries.load(os.environ["R"]+"/frame_b16/frame_v3.blend") as (a,b): b.collections=["frame"]
bpy.context.scene.collection.children.link(b.collections[0])
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1],compress=True)
