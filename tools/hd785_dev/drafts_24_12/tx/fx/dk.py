import bpy,os,time,numpy as np
from mathutils import Vector as V
R=os.environ["R"]; t0=time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
with bpy.data.libraries.load(R+"/show/show_v13.blend") as (a,b): b.collections=[n for n in a.collections if n in ("deck","deck_rails","cab_step","cowl","exterior")]
for c in b.collections: bpy.context.scene.collection.children.link(c)
bpy.context.view_layer.update(); lo,hi=V((-1.40,-4.95,1.1)),V((-0.95,-3.55,3.50)); rm=[]; n=0
for o in list(bpy.context.scene.objects):
    if o.type!="MESH": continue
    v=np.array([(o.matrix_world@V(k))[:] for k in o.bound_box]); 
    if (v.max(0)<np.array(lo)).any() or (v.min(0)>np.array(hi)).any(): rm.append(o)
    else: n+=1
bpy.data.batch_remove(rm); bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/fx/dk.blend",compress=True); print("ИТОГ",n,"деталей палубы у трассы, %.0f с"%(time.time()-t0))
