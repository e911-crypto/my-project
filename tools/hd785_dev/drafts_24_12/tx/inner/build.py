import bpy, sys, os, time, collections
bpy.ops.wm.read_factory_settings(use_empty=True)
import hd785_tx_inner as X, mlib
only = sys.argv[1].split(",") if len(sys.argv) > 1 else None
C = bpy.data.collections.new("tx_inner"); bpy.context.scene.collection.children.link(C); t = time.time()
r = X.build_tx_inner(C, mlib.std_mats(), only); bpy.context.view_layer.update()
print("деталей %d, сеток %d, граней в сетках %d, масса %.1f кг, %.0f с" % (len(C.objects), len({o.data.name for o in C.objects}), sum(len(m.polygons) for m in {o.data for o in C.objects}), sum(o["mass"] for o in C.objects), time.time() - t))
import resource; print("память, МБ:", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
print("замечания булевых:", len(r["warn"]), "незамкнутые:", r["bad"])
if not only: d, n = X.audit(r["n"]); print("по каталогу %d, расхождения:" % n, d)
bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"] + "/tx/inner/" + ("inner.blend" if not only else "p.blend"), compress=False)
