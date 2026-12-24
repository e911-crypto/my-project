"""vb.py valve|relief|seat… — отдельная сборка группы: открытые края, род корпусов, счёт, запись vb_<имя>.blend"""
import bpy, sys, time, collections, bmesh, traceback
import hd785_ext_lib as X, hd785_tc_internals as I, hd785_eng_lib as EL
bpy.ops.wm.read_factory_settings(use_empty=True)
import mlib as ML
t=time.time(); M=ML.std_mats(); NB=len(sys.argv)>2; X.mats(M); n=sys.argv[1]; coll=bpy.data.collections.new("tc"); bpy.context.scene.collection.children.link(coll)
import hd785_tc_valve as T
try:
    if NB: T.body_bm=lambda: I.brick(bmesh.new(),(-202,430,108),(1,0,0),(0,1,0),(0,0,1),10,10,10)          # проба без корпуса
    if n=="valve": T.build_valve(coll,M)
    elif n=="relief": T.build_relief(coll,M,396.0)
    else:
        import hd785_tc_case as C; getattr(C,"build_"+n)(coll,M)
except Exception: traceback.print_exc()
bpy.context.view_layer.update(); c=collections.Counter(); bad=[]
for o in coll.objects:
    s,g,e=I.genus(o); c[o.name.split("@",1)[1].split(".0")[0]]+=1
    if e: bad.append((o.name,e))
    if g>3 or "body" in o.name or "cover@" in o.name: print("род",o.name,(s,g,e),"%.2f кг"%float(o.get("mass",o.get("mass_kg",0)) or 0))
print(dict(c)); print("открытые",bad,"%.0f с"%(time.time()-t)); bpy.ops.wm.save_as_mainfile(filepath="vb_%s.blend"%n,compress=True)
