import bpy,time,sys
bpy.ops.wm.read_factory_settings(use_empty=True)
import hd785_tx_ctrl as T, hd785_eng_lib as L, bmesh
import mlib; M=mlib.std_mats()
c=bpy.data.collections.new("tx_ctrl"); bpy.context.scene.collection.children.link(c)
t=time.time(); k=T.U(c,M,T.F2)
r=T.seat(k); o=c.objects[0]; bm=bmesh.new(); bm.from_mesh(o.data)
import numpy as np
v=np.array([x.co[:] for x in bm.verts])*1e3
chi=len(bm.verts)-len(bm.edges)+len(bm.faces)
print("seat t=%.1f open=%d V=%d mass=%.1f chi=%d box %s %s"%(time.time()-t,sum(not e.is_manifold for e in bm.edges),len(bm.verts),o["mass"],chi,v.min(0).round(1),v.max(0).round(1)))
