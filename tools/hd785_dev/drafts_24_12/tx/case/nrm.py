import bpy, os, sys, time
import hd785_sdf as SD, hd785_tx_out as O, hd785_tx_case as C
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/unit.blend"); bpy.context.view_layer.update()
for o in bpy.data.objects:
    for t,f in (("tx_case@",C.case_field),("tx_rear_case@",C.rear_field)):
        if o.name.startswith(t): s=time.time(); print(o.name, o.matrix_world.to_translation()[:]); SD.field_normals(o.data,f,O.uvw,log=t); print("%.0f с"%(time.time()-s))
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/case/unit.blend")
