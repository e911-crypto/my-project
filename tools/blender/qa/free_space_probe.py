"""Карта свободного места у стенки блока: расстояние (мм) от узлов сетки до ближайшей детали собранного двигателя (кроме SKIP).
Запуск: python3 free_space_probe.py <eng.blend>; окно X0…Z1 и срезы x — в начале файла (машинные мм)."""
import sys, bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src)
SKIP = ("fb_", "of_cartridge")
X0, X1, Y0, Y1, Z0, Z1 = -260, 160, -185, -95, -600, -300
trees = []
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.startswith(SKIP): continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [b.x for b in bb]; ys = [-b.y for b in bb]; zs = [b.z for b in bb]   # Blender → машинные: x, z=−Y, y=Z
    mz = [-b.y for b in bb]; my = [b.z for b in bb]
    if max(xs) * 1e3 < X0 - 30 or min(xs) * 1e3 > X1 + 30: continue
    if max(my) * 1e3 < Y0 - 30 or min(my) * 1e3 > Y1 + 30: continue
    if max(mz) * 1e3 < Z0 - 30 or min(mz) * 1e3 > Z1 + 30: continue
    me = o.evaluated_get(dg).to_mesh()
    vs = [o.matrix_world @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    if ps: trees.append((o.name.split("@")[0], BVHTree.FromPolygons(vs, ps)))
print("objects", len(trees))
for xm in (-230, -180, -130, -95, -60, 0, 60, 120):
    print("x =", xm, "  строки y, столбцы z", list(range(Z0, Z1 + 1, 20)))
    for ym in range(Y1, Y0 - 1, -10):
        row = []
        for zm in range(Z0, Z1 + 1, 20):
            p = Vector((xm / 1e3, -zm / 1e3, ym / 1e3)); best = 99
            for n, t in trees:
                r = t.find_nearest(p, 0.05)
                if r[0] is not None: best = min(best, int(r[3] * 1e3))
            row.append("%2d" % min(best, 99))
        print("%5d " % ym + " ".join(row))
