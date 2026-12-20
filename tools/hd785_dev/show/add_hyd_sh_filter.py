"""Насос рулевого и подъёма → фильтры ВД (H3410-036007, рис. 396; модуль hd785_hyd_sh_filter) — прямо в сцену собранного самосвала.
  python3 add_hyd_sh_filter.py <show.blend>
Монтажный лист — до запуска (qa/install_drawing_m.py, MOD=hd785_hyd_sh_filter): пересечений нет. Здесь — только дешёвые числа:
  место наружной грани кронштейна рамы 561-84-82820 под полками 14 / 15 (лучом), резьба M12 под болты 35 в нём (6 отверстий,
  объём до / после), число основных объектов = 156 по каталогу, массы не нулевые.
Коллекция hyd_sh_filter пересобирается, сцена сохраняется, часть — assets_src/hd785_scene/part_35_hyd_sh_filter.blend."""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mlib import std_mats
import hd785_hyd_sh_filter as F


def drop(name):
    old = bpy.data.collections.get(name)
    if old:
        for o in list(old.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(old)


def volume(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    v = bm.calc_volume(signed=False); bm.free(); return v


# ---- кронштейн рамы: грань под полками и резьба под болты 35
mfb = next(o for o in bpy.data.objects if "561-84-82820" in o.name and o.type == "MESH")
bm = bmesh.new(); bm.from_mesh(mfb.data); bm.transform(mfb.matrix_world)
tree = BVHTree.FromBMesh(bm); bm.free()
holes = []
for b, yc in F.BR_Y.items():
    for zb in F.B35_Z[b]:
        hit = tree.ray_cast(Vector((F.X_MFB + 0.05, yc + 0.010, zb)), Vector((-1, 0, 0)), 0.2)   # в 10 мм от оси (мимо отверстия M12)
        assert hit[0] is not None, "под болтом 35 (Y %.3f, Z %.3f) нет грани кронштейна рамы" % (yc, zb)
        dx = (hit[0].x - F.X_MFB) * 1000
        print("грань кронштейна рамы под болтом 35: Y %.3f Z %.3f — X %.4f (откл. %.1f мм)" % (yc, zb, hit[0].x, dx))
        assert abs(dx) < 2.0, "грань кронштейна рамы не на X_MFB"
        holes.append((Vector((F.X_MFB, yc, zb)), Vector((-1, 0, 0)), 0.0051, 0.022))      # M12: сверло 10,2, глубина 22
if "hyd_sh_m12" not in mfb:
    v0 = volume(mfb)
    bmc = bmesh.new()
    for base, a, r, L in holes:
        u = Vector((0, 1, 0)); v = Vector((0, 0, 1)); p0 = base - a * 0.002
        ra = [bmc.verts.new(p0 + (u * math.cos(2 * math.pi * k / 24) + v * math.sin(2 * math.pi * k / 24)) * r) for k in range(24)]
        rb = [bmc.verts.new(w.co + a * (L + 0.002)) for w in ra]
        bmc.faces.new(ra); bmc.faces.new(rb[::-1])
        for k in range(24):
            bmc.faces.new((ra[k], rb[k], rb[(k + 1) % 24], ra[(k + 1) % 24]))
    bmesh.ops.recalc_face_normals(bmc, faces=list(bmc.faces))
    me = bpy.data.meshes.new("drill"); bmc.to_mesh(me); bmc.free()
    t = bpy.data.objects.new("drill", me); bpy.context.scene.collection.objects.link(t)
    m = mfb.modifiers.new("drill", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = t
    new = bpy.data.meshes.new_from_object(mfb.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mfb.modifiers.remove(m); old = mfb.data; mfb.data = new; bpy.data.meshes.remove(old)
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(me)
    v1 = volume(mfb)
    dv = (v0 - v1) * 1e6
    exp = len(holes) * math.pi * 0.0051 ** 2 * 0.022 * 1e6
    print("кронштейн рамы: объём %.1f → %.1f см³, снято %.2f см³ (ожидалось ≤ %.2f)" % (v0 * 1e6, v1 * 1e6, dv, exp))
    assert 0.3 * exp < dv < 1.05 * exp, "булева операция по кронштейну рамы дала неверный объём"
    mfb["hyd_sh_m12"] = True

drop("hyd_sh_filter")
K = bpy.data.collections.new("hyd_sh_filter"); bpy.context.scene.collection.children.link(K)
objs = F.build(K, std_mats())
for o in objs:
    o["coll"] = "hyd_sh_filter"; o["hide"] = False
n_main = F.count_main(objs)
print("ADD hyd_sh_filter: объектов %d, основных %d (каталог %d), масса %.1f кг" % (len(objs), n_main, F.CATALOG_QTY,
                                                                                  sum(o.get("mass", 0.0) for o in objs)))
assert n_main == F.CATALOG_QTY, "число деталей не по каталогу"
light = [(o.name, o.get("mass", 0.0)) for o in objs if o.get("mass", 0.0) <= 1e-4]
assert not light, "пустые детали: %s" % light[:5]
for o in objs:
    if not o.get("sub") and any(k in o.name for k in ("filter5", "plate16", "bracket1", "block", "hose0_cover", "hose1_cover")):
        print("   %-40s %.2f кг" % (o.name[:40], o["mass"]))
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
# две части: один файл > 100 МБ GitHub не принимает (20.12.2026: 106,6 МБ)
old_one = os.path.join(outdir, "part_35_hyd_sh_filter.blend")
if os.path.exists(old_one):
    os.remove(old_one)
fil = [o for o in objs if any(k in o.name for k in ("_filter5_", "_element8_", "_oring6_", "_backup7_"))]
for suf, ob_ in (("a_filters", fil), ("b_mount_hoses", [o for o in objs if o not in fil])):
    p = os.path.join(outdir, "part_35%s_hyd_sh_filter.blend" % suf[0])
    bpy.data.libraries.write(p, set(ob_), compress=True)
    print("PART 35%s" % suf[0], len(ob_), "%.1f МБ" % (os.path.getsize(p) / 1e6))
    assert os.path.getsize(p) < 95e6, "часть больше 95 МБ"
# часть шасси с кронштейном рамы — переписать с резьбой M12 (иначе load_scene вернёт кронштейн без отверстий)
for pf in sorted(f for f in os.listdir(outdir) if "chassis" in f):
    path = os.path.join(outdir, pf)
    with bpy.data.libraries.load(path) as (df, dt):
        names = list(df.objects)
    if mfb.name in names:
        objs_p = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
        assert len(objs_p) == len(names), "%s: в сцене %d из %d объектов" % (pf, len(objs_p), len(names))
        bpy.data.libraries.write(path, set(objs_p), compress=True)
        print("PART", pf, "переписана:", len(objs_p), "объектов (кронштейн рамы с резьбой M12)")
print("DONE")
