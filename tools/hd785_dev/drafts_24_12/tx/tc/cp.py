"""cp.py pto|rear — проба одного корпуса: отливка + обработка, род, запись cp_<имя>.blend"""
import bpy, sys, time
import hd785_tc_case as C, hd785_tc_internals as I, hd785_eng_lib as EL
t=time.time(); n=sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True)
bm=C.pto_case_bm() if n=="pto" else C.rear_case_bm()
me=bpy.data.meshes.new(n); bm.to_mesh(me); ob=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(ob)
print("РОД",n,I.genus(ob),"ожидаемо",C.GENUS[n],"граней",len(me.polygons),"%.0f с"%(time.time()-t))
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/s/980377828174/scratchpad/w520/tx/tc/cp_%s.blend"%n,compress=True)
