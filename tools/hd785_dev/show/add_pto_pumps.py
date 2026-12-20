"""Насосы на коробке отбора мощности ГТР (F3300-008027…008038, hd785_pto_pumps) — прямо в сцену собранного самосвала,
по одному насосу за запуск (указание заказчика 20.12.2026).
  python3 add_pto_pumps.py <sh|bc|tc> <show.blend>
  sh — насос рулевого и подъёма 705-56-44091 (площадка 4), 149 деталей, часть 32;
  bc — насос охлаждения тормозов 705-52-42220 (площадка 3), 98 деталей, часть 33;
  tc — насос ГТР и КПП 705-95-07122 (площадка 5), 123 детали, часть 34.
Коллекция pto_pump_<ключ> пересобирается, сцена сохраняется, часть пишется в assets_src/hd785_scene/part_NN_pto_pump_<ключ>.blend.
Сетки — полного разрешения, без упрощения (указание заказчика 20.12.2026)."""
import bpy, sys, os
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
key, src = sys.argv[-2], sys.argv[-1]
COUNT = {"sh": 149, "bc": 98, "tc": 123}
PART = {"sh": 32, "bc": 33, "tc": 34}
assert key in COUNT, "ключ насоса: sh | bc | tc"
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mlib import std_mats
import hd785_pto_pumps as PP

# матрица power_tx в сцене должна совпадать с той, по которой модуль ставит насосы (hd785_pto_pumps.COL_U / COL_V / T0)
ref = next(o for o in bpy.data.objects if o.name.startswith("pto_case@561-13-71010"))
mw = ref.matrix_world
du = max(abs(mw[k][0] - PP.COL_U[k]) for k in range(3)) + max(abs(mw[k][2] - PP.COL_V[k]) for k in range(3)) + max(abs(mw[k][3] - PP.T0[k]) for k in range(3))
assert du < 2e-3, "матрица power_tx изменилась: %.4f" % du


def drop(name):
    old = bpy.data.collections.get(name)
    if old:
        for o in list(old.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(old)


drop("pto_pumps")                     # прежняя общая коллекция трёх насосов (до установки по одному)
cn = "pto_pump_" + key
drop(cn)
K = bpy.data.collections.new(cn); bpy.context.scene.collection.children.link(K)
objs = PP.build(K, std_mats(), (key,))
for o in objs:
    o["coll"] = cn; o["hide"] = False
assert len(objs) == COUNT[key], "%s: деталей %d, по каталогу %d" % (key, len(objs), COUNT[key])
print("ADD", cn, len(objs), "масса %.1f кг" % sum(o.get("mass", 0.0) for o in objs))
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
old_all = os.path.join(outdir, "part_32_pto_pumps.blend")
if os.path.exists(old_all):
    os.remove(old_all)
p = os.path.join(outdir, "part_%d_pto_pump_%s.blend" % (PART[key], key))
bpy.data.libraries.write(p, set(objs), compress=True); print("PART", PART[key], len(objs), os.path.getsize(p) // (1 << 20), "МБ")
print("DONE")
