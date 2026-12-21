"""Оптимизация 4 (решение заказчика 21.12.2026): уровни детализации для игры. Вблизи — эксплуатационная модель без изменений
(LOD0 = show_oper.blend), дальше — облегчённые копии. Переход должен быть незаметен (заказчик 21.12.2026: «будет ли заметен
переход?»), поэтому каждый уровень ограничен ОТКЛОНЕНИЕМ формы, а дальность переключения — размером пикселя:
  пиксель на дальности d: s = 2·d·tg(FOV/2) / H; камера игры FOV 50° (camera_rig.gd), H = 1440 строк (с запасом к 900) →
  s = 0,000648·d; уровень с отклонением e включается с d ≥ e / (0,5·0,000648) — разница меньше половины пикселя.

  уровень  отклонение e   с дальности   детали убираются (< 1 пкс)   слияние
  LOD1     5 мм           15 м          меньше 1 см                   нет (детали отдельно)
  LOD2     20 мм          62 м          меньше 4 см                   по материалам
  LOD3     65 мм          200 м         меньше 13 см                  по материалам
Переход в игре — плавный: visibility_range с полосой растворения (fade mode Self, 10 % дальности), не «щелчок»; при узком
FOV (приближение 20–25°) дальности умножаются на tg(25°)/tg(FOV/2) (game/scripts/models/lod_ranges.gd).
Сетка ≤ MIN граней не упрощается. У упрощённых сеток нормали углов переносятся с исходной поверхности. Общие сетки — один раз.
GLB по частям — как их собирает игра (haul_truck.gd): шасси (всё, кроме кузова и колёс; оси Blender → glTF = оси машины =
оси Godot), кузов (коллекция body; в игре узел сдвигается на −BODY_PIVOT), колёса.
Журнал: LOD<n>: деталей, граней (млн), наибольшее отклонение, размер GLB."""
import os
import re
import sys
import time

import bpy

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from opt_lib import transfer_normals, pts, tree  # noqa: E402
from paint_lib import apply as paint  # noqa: E402  палитра по фото заказчика (та же, что у рендеров photo_view.py)
import json  # noqa: E402
import numpy as np  # noqa: E402


def max_dev(A, T):
    d = 0.0
    for p in A.tolist():
        h = T.find_nearest(p)
        if h[0] is not None and h[3] > d:
            d = h[3]
    return d

src = [a for a in sys.argv if a.endswith(".blend")][-1]
out = sys.argv[-1] if not sys.argv[-1].endswith(".blend") else os.path.dirname(src)
os.makedirs(out, exist_ok=True)
LEVELS = [(1, 0.005, 0.01, False), (2, 0.020, 0.04, True), (3, 0.065, 0.13, True)]   # (уровень, отклонение e, м; наименьший размер детали, м; слияние)
if os.environ.get("LEVELS"):                                  # LEVELS=2,3 — только эти уровни (параллельные запуски, по процессу на уровень)
    LEVELS = [lv for lv in LEVELS if str(lv[0]) in os.environ["LEVELS"].split(",")]
STATS_FILE = "lod_stats.json" if not os.environ.get("LEVELS") else "lod_stats_%s.json" % os.environ["LEVELS"].replace(",", "_")
RATIOS = (0.005, 0.01, 0.02, 0.04, 0.08, 0.15, 0.3, 0.6)
MIN = int(os.environ.get("LOD_MIN", "300"))
t0 = time.time()


def export_groups(lvl):
    """GLB по частям: шасси / кузов / колёса (оси glTF из Blender: (x, z, −y) = оси машины = оси Godot)."""
    groups = {"body": [], "wheels": [], "chassis": []}
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.users_collection:
            continue
        cn = o.users_collection[0].name
        groups["body" if cn == "body" else "wheels" if re.match(r"wheel", cn) else "chassis"].append(o)
    sizes = []
    for g, ol in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in ol:
            o.select_set(True)
        gp = os.path.join(out, "hd785_%s_lod%d.glb" % (g, lvl))
        bpy.ops.export_scene.gltf(filepath=gp, export_format="GLB", use_selection=True, export_apply=False,
                                  export_normals=True, export_materials="EXPORT")
        sizes.append("%s %.0f МБ" % (g, os.path.getsize(gp) / 1e6))
    tris = sum(sum(len(p.vertices) - 2 for p in m.polygons) for m in bpy.data.meshes if m.users)
    inst = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    STATS[lvl] = {"objects": sum(1 for o in bpy.data.objects if o.type == "MESH"), "tris_unique": tris, "tris_drawn": inst}
    json.dump(STATS, open(os.path.join(out, STATS_FILE), "w"), ensure_ascii=False, indent=1)
    return sizes


STATS = {}
# LOD0 — эксплуатационная модель без изменений (только палитра для игры); SKIP0=1 — уже выгружен
if not os.environ.get("SKIP0"):
  bpy.ops.wm.open_mainfile(filepath=src)
  paint(bpy, bpy.data.objects)
  print("LOD0: объектов %d; GLB: %s (%.0f с)" % (sum(1 for o in bpy.data.objects if o.type == "MESH"), ", ".join(export_groups(0)), time.time() - t0), flush=True)

rng = np.random.default_rng(2)
for lvl, tol, size, merge in LEVELS:
    bpy.ops.wm.open_mainfile(filepath=src)
    paint(bpy, bpy.data.objects)
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    gone = 0
    for o in objs:
        if max(o.dimensions) < size:
            me = o.data; bpy.data.objects.remove(o, do_unlink=True); gone += 1
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
    users = {}
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data is not None:
            users.setdefault(o.data.name, []).append(o)
    f0 = sum(len(bpy.data.meshes[m].polygons) for m in users)
    dmax = 0.0
    for mname, us in users.items():
        me = bpy.data.meshes[mname]
        if len(me.polygons) <= MIN or us[0].modifiers:
            continue
        o = us[0]
        P0 = pts(me); T0 = tree(P0, me); S0 = P0[rng.choice(len(P0), min(20000, len(P0)), replace=False)]
        best = None; lo_i, hi_i = 0, len(RATIOS) - 1
        while lo_i <= hi_i:                                 # наименьшая доля, при которой отклонение ≤ e (деление пополам)
            mid = (lo_i + hi_i) // 2; r = max(RATIOS[mid], MIN / len(me.polygons))
            md = o.modifiers.new("lod", "DECIMATE"); md.decimate_type = "COLLAPSE"; md.ratio = r; md.use_collapse_triangulate = False
            dg.update()
            new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.remove(md)
            P1 = pts(new)
            d = max(max_dev(S0, tree(P1, new)), max_dev(P1[rng.choice(len(P1), min(20000, len(P1)), replace=False)], T0)) if len(P1) > 3 else 1e9
            if d <= tol:
                if best is not None:
                    bpy.data.meshes.remove(best[0])
                best = (new, d); hi_i = mid - 1
            else:
                bpy.data.meshes.remove(new); lo_i = mid + 1
        if best is None:
            continue
        new, d = best; dmax = max(dmax, d)
        transfer_normals(me, new, T0, P0)
        for u in us:
            u.data = new
        new.name = mname; bpy.data.meshes.remove(me)
    if merge:                                               # слияние по материалам (вызовы отрисовки): кузов, колёса, остальное — отдельно
        import collections
        bucket = collections.defaultdict(list)
        for o in bpy.data.objects:
            if o.type != "MESH" or not o.users_collection:
                continue
            cn = o.users_collection[0].name
            g = "body" if cn == "body" else "wheels" if re.match(r"wheel", cn) else "chassis"
            m = o.data.materials[0].name if len(o.data.materials) else "-"
            bucket[(g, m)].append(o)
        for (g, m), ol in bucket.items():
            if len(ol) < 2:
                continue
            for o in ol:
                o.data = o.data.copy()                      # общие сетки — отдельные копии перед слиянием
            with bpy.context.temp_override(active_object=ol[0], selected_editable_objects=ol):
                bpy.ops.object.join()
            ol[0].name = "lod%d_%s_%s" % (lvl, g, m)
    f1 = sum(len(m.polygons) for m in bpy.data.meshes if m.users)
    p = os.path.join(out, "hd785_lod%d.blend" % lvl)
    bpy.ops.wm.save_as_mainfile(filepath=p)
    sizes = export_groups(lvl)
    STATS[lvl]["dev_mm"] = round(dmax * 1000, 1); STATS[lvl]["tol_mm"] = tol * 1000
    json.dump(STATS, open(os.path.join(out, STATS_FILE), "w"), ensure_ascii=False, indent=1)
    print("LOD%d: объектов %d (убрано мельче %.2f м: %d), граней %.1f → %.1f млн, наибольшее отклонение %.1f мм (допуск %.0f); GLB: %s (%.0f с)"
          % (lvl, len(bpy.data.objects), size, gone, f0 / 1e6, f1 / 1e6, dmax * 1000, tol * 1000, ", ".join(sizes), time.time() - t0), flush=True)
print("DONE")
