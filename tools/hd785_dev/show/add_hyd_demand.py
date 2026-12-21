"""Распределительный клапан рулевого управления 702-21-02700 (hd785_hyd_demand: H0100-011007…011010) — в сцену самосвала.
  python3 add_hyd_demand.py <show.blend>
За одну загрузку сцены:
  1) в листе кронштейна бака 561-60-81141 — 3 проходных отверстия Ø13,5 под болты крепления 01010-81230 (каждая оболочка отдельно,
     объём до и после);
  2) коллекция hyd_demand пересобирается; число деталей = каталогу (72), пустых нет.
Сцена сохраняется; часть 37 (клапан), часть с кронштейном бака переписывается."""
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
import hd785_hyd_demand as D  # noqa: E402
from scene_drill import drill_islands, mach  # noqa: E402

M = std_mats()


def drop(name):
    old = bpy.data.collections.get(name)
    if old:
        for o in list(old.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(old)


# 1) кронштейн бака: 3 отверстия Ø13,5 через лист 9 мм (сверло от 1 мм над листом на 13 мм вниз)
br = [o for o in bpy.data.objects if o.name.split("@")[0] == "hydtank_bracket_front"]
assert len(br) == 1, [o.name for o in br]
br = br[0]
drilled_now = False
if br.get("hyd_dv_m12"):
    print("кронштейн: уже просверлен")
else:
    BH = [(mach(p + a * -0.001), mach(a), r, 0.013) for p, a, r, _ in D.bracket_holes()]
    v0 = HF._volume_of(br)
    drill_islands(br, BH)
    v1 = HF._volume_of(br)
    exp = 3 * math.pi * 6.75 ** 2 * 9.0 / 1000.0
    dv = (v0 - v1) * 1e6
    print("%s: объём %.1f → %.1f см³, снято %.2f см³ (ожидалось ≈ %.2f)" % (br.name[:40], v0 * 1e6, v1 * 1e6, dv, exp))
    assert 0.7 * exp < dv < 1.1 * exp, "булева операция дала неверный объём"
    br["hyd_dv_m12"] = True
    drilled_now = True

# 2) узел
drop("hyd_demand")
K = bpy.data.collections.new("hyd_demand"); bpy.context.scene.collection.children.link(K)
objs = D.build(K, M)
for o in objs:
    o["coll"] = "hyd_demand"; o["hide"] = False
n_main = D.count_main(objs)
print("ADD hyd_demand: объектов %d, основных %d (каталог %d), масса %.2f кг" % (len(objs), n_main, D.CATALOG_QTY, sum(o.get("mass", 0.0) for o in objs)))
assert n_main == D.CATALOG_QTY, "число деталей не по каталогу"
light = [(o.name, o.get("mass", 0.0)) for o in objs if o.get("mass", 0.0) <= 1e-6]
assert not light, "пустые детали: %s" % light[:5]
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)

outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
p = os.path.join(outdir, "part_37_hyd_demand.blend")
bpy.data.libraries.write(p, set(objs), compress=True); print("PART 37", len(objs), "%.1f МБ" % (os.path.getsize(p) / 1e6))
changed = {br.name} if drilled_now else set()        # часть с кронштейном — только если он сверлился в этом запуске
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
