"""Всасывающая линия насоса рулевого и подъёма (hd785_hyd_suction: H3410-036012, H0100-011013, F3300-008044) — в сцену самосвала.
  python3 add_hyd_suction.py <show.blend>
За одну загрузку сцены:
  1) насосы рулевого/подъёма (sh) и охлаждения тормозов (bc) пересобираются — торец всасывающего порта секций S перенесён
     в плоскость грани секции (hd785_pto_pumps.Q_WALL_IN, фото 705-56-44090): рамка стыка свисала на 12 мм ниже торца;
  2) в наружной стенке левого лонжерона — 2 резьбовых отверстия M12 под болты 11 кронштейна 7 (каждая оболочка рамы отдельно);
  3) в баке — проход порта и 4 отверстия M12 через стенку 6 мм (накладка изнутри — деталь узла);
  4) коллекция hyd_suction пересобирается; число деталей = каталогу, пустых нет.
Сцена сохраняется; части: 32 / 33 (насосы), 36 (всасывающая линия), части шасси с рамой и баком переписываются."""
import bpy
import bmesh
import math
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mathutils import Vector  # noqa: E402
from mlib import std_mats  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_pto_pumps as PP  # noqa: E402
import hd785_hyd_suction as H  # noqa: E402
from scene_drill import mach, drilled  # noqa: E402

ref = next(o for o in bpy.data.objects if o.name.startswith("pto_case@561-13-71010"))
mw = ref.matrix_world
du = max(abs(mw[k][0] - PP.COL_U[k]) for k in range(3)) + max(abs(mw[k][2] - PP.COL_V[k]) for k in range(3)) + max(abs(mw[k][3] - PP.T0[k]) for k in range(3))
assert du < 2e-3, "матрица power_tx изменилась: %.4f" % du
M = std_mats()


def drop(name):
    old = bpy.data.collections.get(name)
    if old:
        for o in list(old.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(old)


# 1) насосы sh и bc
COUNT = {"sh": 149, "bc": 98}
pumps = {}
for key in ("sh", "bc"):
    cn = "pto_pump_" + key
    drop(cn)
    K = bpy.data.collections.new(cn); bpy.context.scene.collection.children.link(K)
    objs = PP.build(K, M, (key,))
    for o in objs:
        o["coll"] = cn; o["hide"] = False
    assert len(objs) == COUNT[key], "%s: деталей %d, по каталогу %d" % (key, len(objs), COUNT[key])
    pumps[key] = objs
    print("PUMP", cn, len(objs), "масса %.1f кг" % sum(o.get("mass", 0.0) for o in objs))

# 2) рама: резьба M12 под болты 11 (стенка лонжерона 22 мм — сквозное отверстие)
fr = [o for o in bpy.data.objects if o.name.startswith("frame_weldment")]
assert len(fr) == 1, [o.name for o in fr]
fr = fr[0]
FH = [(mach(p), mach(a), r, 0.024) for p, a, r, _ in H.frame_holes()]
drilled(fr, FH, "hyd_su_m12", 2 * math.pi * 0.0051 ** 2 * 0.022 * 1e6)

# 3) бак: проход порта и 4 отверстия M12 через стенку 6 мм
tk = [o for o in bpy.data.objects if o.name.startswith("hydtank@561-84-8A561")]
assert len(tk) == 1, [o.name for o in tk]
tk = tk[0]
P, holes = H.tank_pad_and_holes()
TH = [(mach(p), mach(a), r, H.T_WALL + 0.004) for p, a, r, _ in holes]
drilled(tk, TH, "hyd_su_port", math.pi * (sum(h[2] ** 2 for h in TH)) * H.T_WALL * 1e6)

# 4) узел
drop("hyd_suction")
K = bpy.data.collections.new("hyd_suction"); bpy.context.scene.collection.children.link(K)
objs = H.build(K, M)
objs.append(H.build_tank_pad(K, M))
for o in objs:
    o["coll"] = "hyd_suction"; o["hide"] = False
n_main = H.count_main(objs)
print("ADD hyd_suction: объектов %d, основных %d (каталог %d), масса %.1f кг" % (len(objs), n_main, H.CATALOG_QTY, sum(o.get("mass", 0.0) for o in objs)))
assert n_main == H.CATALOG_QTY, "число деталей не по каталогу"
light = [(o.name, o.get("mass", 0.0)) for o in objs if o.get("mass", 0.0) <= 1e-4]
assert not light, "пустые детали: %s" % light[:5]
for o in objs:
    if not o.get("sub") and any(k in o.name for k in ("tube81", "bracket7", "hose5_cover", "coupling13")):
        print("   %-40s %.2f кг" % (o.name[:40], o["mass"]))
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)

outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
for key, part in (("sh", 32), ("bc", 33)):
    p = os.path.join(outdir, "part_%d_pto_pump_%s.blend" % (part, key))
    bpy.data.libraries.write(p, set(pumps[key]), compress=True); print("PART", part, len(pumps[key]), "%.1f МБ" % (os.path.getsize(p) / 1e6))
p = os.path.join(outdir, "part_36_hyd_suction.blend")
bpy.data.libraries.write(p, set(objs), compress=True); print("PART 36", len(objs), "%.1f МБ" % (os.path.getsize(p) / 1e6))
changed = {fr.name, tk.name}
for pf in sorted(f for f in os.listdir(outdir) if f.endswith(".blend")):
    path = os.path.join(outdir, pf)
    with bpy.data.libraries.load(path) as (df, dt):
        names = list(df.objects)
    if changed & set(names):
        objs_p = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
        assert len(objs_p) == len(names), "%s: в сцене %d из %d объектов" % (pf, len(objs_p), len(names))
        bpy.data.libraries.write(path, set(objs_p), compress=True)
        print("PART", pf, "переписана:", len(objs_p), "объектов (", ", ".join(sorted(changed & set(names))), ")")
print("DONE")
