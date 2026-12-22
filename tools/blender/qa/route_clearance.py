"""Монтажный лист трубопровода «на бумаге»: зазоры от осей труб / рукавов (с их радиусом) до всех деталей собранной сцены.

  BLEND=show.blend MOD=hd785_chargeair [FN=routes] [SKIP=regex] [WARN=3] python3 route_clearance.py

Модуль MOD отдаёт FN() → [(имя, обозначение, рисунок, вид, точки оси (машинные оси), Rнар)] и centerline(вид, точки).
Для каждой точки оси (шаг 10 мм) — расстояние до ближайшей поверхности каждой соседней детали минус радиус; если точка оси внутри
детали (лучи, 4 из 5) — зазор отрицательный. Печать: по каждой детали трассы — худшие соседи; итог — число конфликтов (< 0) и
близких (< WARN мм). Детали, которые меняются вместе с трассой (SKIP), не учитываются — их проверять отдельно.
"""
import os, sys, re, importlib
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
MOD = importlib.import_module(os.environ.get("MOD", "hd785_chargeair"))
pieces = getattr(MOD, os.environ.get("FN", "routes"))()
skip = os.environ.get("SKIP"); warn = float(os.environ.get("WARN", "3")) / 1000.0
own = tuple(os.environ.get("OWN", "ca_").split(","))
dg = bpy.context.evaluated_depsgraph_get()


def bl(p):
    return Vector((p.x, -p.z, p.y))


DIRS = [Vector(d).normalized() for d in ((0.731, 0.412, 0.544), (-0.377, 0.823, 0.425), (0.291, -0.518, 0.804), (-0.642, -0.335, -0.690), (0.517, 0.683, -0.516))]


def inside(t, p):
    v = 0
    for d in DIRS:
        n = 0; q = p.copy()
        for _ in range(100):
            h = t.ray_cast(q, d)
            if h[0] is None:
                break
            n += 1; q = h[0] + d * 1e-5
        v += n % 2
    return v >= 4


P = []
for name, pn, fig, kind, pts, r in pieces:
    C = [bl(p) for p in MOD.centerline(kind, pts)]
    P.append((name, pn, kind, C, r))
lo = Vector([min(min(c[i] for c in p[3]) for p in P) - 0.15 for i in range(3)])
hi = Vector([max(max(c[i] for c in p[3]) for p in P) + 0.15 for i in range(3)])
T = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.startswith(own) or (skip and re.search(skip, o.name)):
        continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if any(max(b[i] for b in bb) < lo[i] or min(b[i] for b in bb) > hi[i] for i in range(3)):
        continue
    me = o.evaluated_get(dg).to_mesh(); mw = o.matrix_world
    if len(me.polygons):
        T[o.name] = (BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]),
                     [min(b[i] for b in bb) for i in range(3)], [max(b[i] for b in bb) for i in range(3)])
    o.evaluated_get(dg).to_mesh_clear()
print("соседей в окне:", len(T))
bad = near = 0
for name, pn, kind, C, r in P:
    worst = {}
    for p in C:
        for on, (t, a, b) in T.items():
            if any(p[i] < a[i] - r - 0.05 or p[i] > b[i] + r + 0.05 for i in range(3)):
                continue
            h = t.find_nearest(p, r + 0.05)
            if h[0] is None:
                continue
            c = h[3] - r
            if c < 0.02 and inside(t, p):
                c = -h[3] - r
            if on not in worst or c < worst[on][0]:
                worst[on] = (c, p)
    L = sorted(worst.items(), key=lambda kv: kv[1][0])
    nb = sum(1 for k, (c, p) in L if c < 0); nn = sum(1 for k, (c, p) in L if 0 <= c < warn)
    bad += nb; near += nn
    print("%-16s %-14s %-9s R%.4f  конфликтов %d, близко %d" % (name, pn, kind, r, nb, nn))
    for k, (c, p) in L[:6]:
        if c < 0.03:
            print("      %+7.1f мм  %-60s  у (%.3f, %.3f, %.3f)" % (c * 1e3, k[:60], p.x, p.z, -p.y))
print("ИТОГ: конфликтов %d, ближе %.0f мм: %d" % (bad, warn * 1e3, near))
