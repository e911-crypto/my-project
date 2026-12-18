"""Пересечения деталей: BLEND=файл.blend [COLL=коллекция] [PREFIX=тег1,тег2] [MIN=1.0] python3 pair_overlap.py
1) кандидаты — пары мешей, у которых треугольники пересекаются или касаются (BVHTree.overlap, мировые координаты);
2) для каждой пары — объём пересечения булевой операцией EXACT INTERSECT (мм³);
3) печать пар с объёмом ≥ MIN мм³ (по умолчанию 1 мм³), сортировка по объёму.
Касание по плоскости даёт 0 мм³ (BVH ловит его как «пересечение» — поэтому нужен шаг 2). Посадки (резьба в отверстии,
кольцо в канавке) дают малые объёмы от многоугольной аппроксимации — их классифицирует человек по списку.
PREFIX — проверять только пары, где хотя бы одна деталь начинается с одного из тегов (имя «тег@номер@рисунок»)."""
import os
import sys
import time

import bpy  # noqa: E402 — bpy первым: после него доступны bmesh и mathutils
import bmesh
from mathutils.bvhtree import BVHTree

bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
CN = os.environ.get("COLL")
objs = [o for o in (bpy.data.collections[CN].all_objects if CN else bpy.data.objects) if o.type == "MESH"]
PF = tuple(p for p in os.environ.get("PREFIX", "").split(",") if p)
MIN = float(os.environ.get("MIN", "1.0"))
t0 = time.time()
trees, boxes = {}, {}
for o in objs:
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    trees[o.name] = BVHTree.FromBMesh(bm)
    xs = [v.co for v in bm.verts]
    boxes[o.name] = (tuple(min(c[i] for c in xs) for i in range(3)), tuple(max(c[i] for c in xs) for i in range(3)))
    bm.free()


def box_hit(a, b):
    (a0, a1), (b0, b1) = boxes[a], boxes[b]
    return all(a0[i] <= b1[i] and b0[i] <= a1[i] for i in range(3))


def vol(a, b):
    c = a.copy(); c.data = a.data.copy(); bpy.context.scene.collection.objects.link(c)
    d = b.copy(); d.data = b.data.copy(); bpy.context.scene.collection.objects.link(d)
    m = c.modifiers.new("i", "BOOLEAN"); m.operation = "INTERSECT"; m.solver = "EXACT"; m.object = d
    ev = c.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(c.matrix_world)
    v = abs(bm.calc_volume(signed=True)) if bm.faces else 0.0
    bm.free(); ev.to_mesh_clear()
    md, me2 = c.data, d.data
    bpy.data.objects.remove(c); bpy.data.objects.remove(d)
    bpy.data.meshes.remove(md); bpy.data.meshes.remove(me2)
    return v * 1e9


cand = []
names = [o.name for o in objs]
for i, a in enumerate(names):
    for b in names[i + 1:]:
        if PF and not (a.startswith(PF) or b.startswith(PF)):
            continue
        if box_hit(a, b) and trees[a].overlap(trees[b]):
            cand.append((a, b))
print("CANDIDATES", len(cand), "за", round(time.time() - t0, 1), "с", flush=True)
res = []
for k, (a, b) in enumerate(cand):
    v = vol(bpy.data.objects[a], bpy.data.objects[b])
    if v >= MIN:
        res.append((v, a, b))
    if k % 200 == 0:
        print("  ...", k, flush=True)
res.sort(reverse=True)
print("PAIRS ≥ %.1f мм³: %d" % (MIN, len(res)))
for v, a, b in res:
    print("VOL %10.1f  %-55s x %s" % (v, a[:55], b[:55]))
