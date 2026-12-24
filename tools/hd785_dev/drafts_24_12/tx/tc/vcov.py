"""vcov.py — лепестки: шестерни, крышки, крепёж, трубка 46930, пробки (без отливок корпусов) → vcov.blend"""
import bpy, sys, time
import hd785_ext_lib as X, hd785_tc_internals as I, hd785_eng_lib as EL
bpy.ops.wm.read_factory_settings(use_empty=True)
import mlib as ML
t=time.time(); M=ML.std_mats(); X.mats(M); coll=bpy.data.collections.new("tc"); bpy.context.scene.collection.children.link(coll)
import hd785_tc_case as C
I.build_pto(coll,M); C.build_pto(coll,M,body=False); C.build_lube(coll,M); bpy.context.view_layer.update()
print("открытые",[(o.name,I.genus(o)) for o in coll.objects if I.genus(o)[2]],"%.0f с"%(time.time()-t)); bpy.ops.wm.save_as_mainfile(filepath="vcov.blend",compress=True)
