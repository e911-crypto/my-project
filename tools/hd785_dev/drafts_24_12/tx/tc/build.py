"""build.py — сборка узла ГТР: PART=int (внутренности), case (корпуса и группы 004…009), all. Результат OUT."""
import bpy, os, sys, time, traceback, collections
import hd785_ext_lib as X, hd785_tc_internals as I, hd785_eng_lib as EL
t0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
import mlib as ML
M=ML.std_mats(); print('материалы',sorted(M))
X.mats(M); coll=bpy.data.collections.new("tc"); bpy.context.scene.collection.children.link(coll); part=os.environ.get("PART","all")
if part in ("int","all"): I.build_internals(coll,M); print("ВНУТРЕННОСТИ %.0f с"%(time.time()-t0),flush=True)
if part in ("case","all"):
    import hd785_tc_case as C
    C.build_case(coll,M); print("КОРПУСА %.0f с"%(time.time()-t0),flush=True)
bpy.context.view_layer.update(); EL.purge(); bpy.ops.wm.save_as_mainfile(filepath=os.environ["OUT"],compress=True)
n=0; bad=[]
for o in coll.objects:
    b=__import__("bmesh").new(); b.from_mesh(o.data); e=sum(not x.is_manifold for x in b.edges); b.free(); n+=1
    if e: bad.append((o.name,e))
print("ДЕТАЛЕЙ",n,"с открытыми краями",bad,"масса %.0f кг"%sum(float(o.get("mass",o.get("mass_kg",0)) or 0) for o in coll.objects),"%.0f с"%(time.time()-t0))
