# pm.py <ключ> — насос ГТР в осях машины по новой позе -> pm_<ключ>.blend
import bpy, sys, os, time, numpy as np
t=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); k=sys.argv[1]; c=bpy.data.collections.new("pto_pump_"+k); bpy.context.scene.collection.children.link(c)
import mlib, hd785_pto_pumps as PP; PP.build(c,mlib.std_mats(),(k,)); bpy.context.view_layer.update()
P=np.array([o.matrix_world@__import__("mathutils").Vector(q) for o in c.objects for q in o.bound_box]); print(k,"деталей",len(c.objects),"габарит",P.min(0).round(3),P.max(0).round(3),"масса %.1f"%sum(o.get("mass",0) for o in c.objects),"%.0f с"%(time.time()-t))
bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/pm/pm_%s.blend"%k,compress=True)
