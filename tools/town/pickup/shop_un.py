"""Узлы самосвала для цеха: shop_un.py <часть.blend> <выход.blend> "имя=регулярное выражение" … — каждый узел в свою коллекцию, ставится в начало координат (середина рамки, низ на 0), сетки упрощаются."""
import sys, os, re, time, math, bpy, numpy as np
from mathutils import Vector, Matrix
SH = "/home/user/my-project/tools/hd785_dev/show"; sys.path.insert(0, SH)
import lite_mesh as LM, paint_lib as PL
srcs = sys.argv[1].split(","); dst = sys.argv[2]; t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; bpy.context.preferences.filepaths.save_version = 0
import json
MAN = {r["name"]: r["coll"] for r in json.load(open("/home/user/my-project/assets_src/hd785_scene/show_manifest.json"))["rows"]}
for f in srcs:
    with bpy.data.libraries.load(f) as (s, d): d.objects = list(s.objects)
    for o in d.objects:
        if o is not None and o.name not in sc.collection.objects: sc.collection.objects.link(o); PL.COLL[o.name] = MAN.get(o.name, "blk" if "engine" in f else "chassis")
bpy.context.view_layer.update(); ALL = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons)]; print("деталей", len(ALL), "%.0f с" % (time.time() - t0), flush=True); W = {o.name: o.matrix_world.copy() for o in ALL}; use = set()
OUT = []
for q in sys.argv[3:]:
    nm, rx = q.split("=", 1); side = None
    if rx.startswith("+") or rx.startswith("-"): side, rx = rx[0], rx[1:]
    rx = re.compile(rx); cx = lambda o: sum((W[o.name] @ Vector(b)).x for b in o.bound_box) / 8; L = [o for o in ALL if rx.search(o.name) and (side is None or (cx(o) > 0) == (side == "+"))]
    print(nm, "деталей", len(L), "граней %.2f млн" % (sum(len(o.data.polygons) for o in L) / 1e6), sorted({o.name.split("@")[0] for o in L})[:26]); use |= {o.name for o in L}; OUT.append((nm, L))
keepo = [o for o in ALL if o.name in use]; PL.apply(bpy, keepo)
for o in keepo: o.parent = None; o.matrix_world = W[o.name]; o["unit"] = next(n for n, L in OUT if o in L); o["coll"] = PL.COLL.get(o.name, "")
bpy.data.batch_remove([o for o in bpy.data.objects if o.name not in use]); a, b = LM.run(keepo, .0006, .02); print("треугольников %.2f → %.2f млн" % (a / 1e6, b / 1e6))
for n, L in OUT:
    P = np.array([(o.matrix_world @ Vector(q))[:] for o in L for q in o.bound_box]); print("рамка", n, P.min(0).round(3), P.max(0).round(3))
bpy.data.batch_remove([m for m in bpy.data.meshes if not m.users]); bpy.ops.wm.save_as_mainfile(filepath=dst); print("СОХРАНЕНО %.0f с" % (time.time() - t0))
