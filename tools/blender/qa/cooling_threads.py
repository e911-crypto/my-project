# Запуск: PYTHONPATH=<bpy> python3 tools/blender/qa/cooling_threads.py  (строит узел в пустой сцене, ~1 мин)
"""Пробная сборка узла охлаждения + проверка резьбы: для каждого болта «в резьбу» (into) — точки на окружности r + 2 мм вокруг оси
через 3 мм по глубине; длина участка, где ≥ 6 из 8 точек в металле детали (чётность по каждой оболочке), — длина резьбы в металле."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import hd785_radiator as R
import hd785_grille as G
from hd785_frame import _bl
from mlib import std_mats
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
K = bpy.data.collections.new("cooling"); bpy.context.scene.collection.children.link(K)
REC = []
_hole = R.hole
def hole(o, p, a, r, L):
    REC.append((o.name, Vector(p), Vector(a).normalized(), r, L)); _hole(o, p, a, r, L)
R.hole = hole
objs = R.build_radiator(K, std_mats())
objs += G.build_grille(K, std_mats(), objs)
by = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
DIRS = [Vector(d).normalized() for d in ((0.731, 0.412, 0.544), (-0.377, 0.823, 0.425), (0.291, -0.518, 0.804), (-0.642, -0.335, -0.690), (0.517, 0.683, -0.516))]
TT = {}
def trees(o):
    if o.name in TT: return TT[o.name]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); mw = o.matrix_world; out = []
    for comp in R._islands(bm):
        vs = sorted({v.index for f in comp for v in f.verts}); m = {i: k for k, i in enumerate(vs)}
        out.append(BVHTree.FromPolygons([mw @ bm.verts[i].co for i in vs], [tuple(m[v.index] for v in f.verts) for f in comp]))
    bm.free(); TT[o.name] = out; return out
def inside(t, p):
    v = 0
    for d in DIRS:
        n = 0; q = p.copy()
        for _ in range(100):
            h = t.ray_cast(q, d)
            if h[0] is None: break
            n += 1; q = h[0] + d * 1e-5
        v += n % 2
    return v >= 4
bad = 0; n = 0
for name, p, a, r, L in REC:
    d = round((r + 0.0009) * 2 * 1000)
    if abs((r + 0.0009) * 2 * 1000 - d) > 0.05 or d not in (8, 10, 12, 14, 16, 20):
        continue                                        # сквозное отверстие
    o = by.get(name)
    if o is None: continue
    n += 1; TS = trees(o)
    pb = Vector(_bl(p)); ab = Vector(_bl(p + a)) - pb
    u = ab.orthogonal().normalized(); w = ab.cross(u)
    eng = 0.0; t = 0.004
    while t < L - 0.003:
        c = pb + ab * t
        k = sum(1 for j in range(8) if any(inside(T, c + (u * math.cos(j * math.pi / 4) + w * math.sin(j * math.pi / 4)) * (r + 0.002)) for T in TS))
        if k >= 6: eng += 0.003
        t += 0.003
    if eng < 0.6 * d / 1000:
        bad += 1
        print("МАЛО РЕЗЬБЫ M%d в %-46s (%.3f %.3f %.3f): %.1f мм" % (d, name, p.x, p.y, p.z, eng * 1000))
print("РЕЗЬБОВЫХ ОТВЕРСТИЙ", n, "С МАЛОЙ РЕЗЬБОЙ", bad)
