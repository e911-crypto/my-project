import bpy, sys, time; t=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); c=bpy.data.collections.new("tx"); bpy.context.scene.collection.children.link(c)
import mlib, numpy as np; M=mlib.std_mats(); import hd785_tx_out as O; O.build(c,M) if sys.argv[3:] else O.castings(c,M,float(sys.argv[2])); print("%.0f с"%(time.time()-t),flush=True); sys.argv[3:] or O.build(c,M)
for o in c.objects:
    if o.name.startswith(("tx_case","tx_rear","tx_out_sh","tx_out_cov")): b=np.array([v[:] for v in o.bound_box])*1e3; print(o.name,b.min(0).round(0),b.max(0).round(0),"масса %.1f"%o.get("mass",0))
print("деталей",len(c.objects),"%.0f с"%(time.time()-t)); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
