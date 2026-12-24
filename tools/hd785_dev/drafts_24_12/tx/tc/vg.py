"""vg.py — группы навески без отливок 71010 / 83111 / 76611 (дешёвая проба): открытые края, счёт, запись vg.blend"""
import bpy, bmesh, sys, time, collections, traceback
import hd785_ext_lib as X, hd785_tc_internals as I, hd785_eng_lib as EL
bpy.ops.wm.read_factory_settings(use_empty=True)
import mlib as ML
t=time.time(); M=ML.std_mats(); X.mats(M); coll=bpy.data.collections.new("tc"); bpy.context.scene.collection.children.link(coll)
import hd785_tc_case as C
for n,kw in (("rear",dict(body=False)),("pto",dict(body=False)),("lube",{}),("seat",{})):
    if len(sys.argv)>1 and n not in sys.argv[1:]: continue
    try: getattr(C,"build_"+n)(coll,M,**kw); print(n,"%.0f с"%(time.time()-t),flush=True)
    except Exception: traceback.print_exc()
bpy.context.view_layer.update(); c=collections.Counter(); bad=[]
for o in coll.objects:
    s,g,e=I.genus(o); c[o.name.split("@",1)[1].split(".0")[0]]+=1
    if e: bad.append((o.name,e))
    if g>2: print("род",o.name,(s,g,e),"%.2f кг"%float(o.get("mass",o.get("mass_kg",0)) or 0))
print(dict(c)); print("открытые",bad,"%.0f с"%(time.time()-t)); bpy.ops.wm.save_as_mainfile(filepath="vg.blend",compress=True)
