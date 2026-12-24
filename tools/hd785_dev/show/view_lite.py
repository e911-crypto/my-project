"""Облегчение копии для кадров: python3 view_lite.py <копия.blend> <выход.blend> [отклонение, мм = 1]. Модель не меняется, только копия для кадров:
на кадре всей машины пиксель — 6…7 мм. Зачем: копия после view_cull.py занимала 22 ГБ при 15 ГБ памяти, рендер шёл через диск (24.12.2026)."""
import bpy, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lite_mesh as LM
t0 = time.time(); src, dst = sys.argv[1:3]; tol = float(sys.argv[3]) / 1000 if len(sys.argv) > 3 else 0.001
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
bpy.data.batch_remove([o for o in bpy.data.objects if o.type == "MESH" and o.hide_render])                                  # колёса-образцы в начале координат
a, b = LM.run([o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons)], tol, 0.01)
print("треугольников %.1f → %.1f млн, %.0f с" % (a / 1e6, b / 1e6, time.time() - t0), flush=True); bpy.data.batch_remove([m for m in bpy.data.meshes if not m.users])
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=False); print("SAVED %.0f с" % (time.time() - t0))
