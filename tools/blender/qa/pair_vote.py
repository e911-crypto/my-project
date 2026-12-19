"""Объём пересечения деталей точками с голосованием лучей в 4 направлениях (для рамы и других сеток из перекрывающихся оболочек,
где чётность одного луча врёт). python3 pair_vote.py <сцена.blend> <подстрока имён A> <подстрока имён B> [шаг, м = 0.004]
Печать по каждой детали A: число точек A, распределение «сколько направлений считают точку внутри B» (0…4), объём при 4 из 4
и при ≥3 из 4 (см³) и габарит точек ≥3."""
import bpy, sys, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
src, ka, kb = args[0], args[1], args[2]; h = float(args[3]) if len(args) > 3 else 0.004
bpy.ops.wm.open_mainfile(filepath=src)
DIRS = [Vector(d).normalized() for d in ((1, 0.0123, 0.0071), (-1, 0.013, -0.006), (0.011, -0.007, 1), (0.009, 1, 0.004))]
def bvh(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); bm.free(); return t
def bb(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]; return np.min(cs, 0), np.max(cs, 0)
def ins(t, p, d):
    n = 0; q = Vector(p)
    for _ in range(64):
        hit = t.ray_cast(q, d)
        if hit[0] is None: break
        n += 1; q = hit[0] + d * 1e-5
    return n % 2 == 1
ms = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.polygons)]
A = [o for o in ms if ka in o.name]; Bs = [o for o in ms if kb in o.name]
for a in A:
    ta = bvh(a); a0, a1 = bb(a)
    for b in Bs:
        b0, b1 = bb(b); lo, hi = np.maximum(a0, b0), np.minimum(a1, b1)
        if np.any(lo >= hi): continue
        tb = bvh(b)
        pts = [(x, y, z) for x in np.arange(lo[0] + h / 2, hi[0], h) for y in np.arange(lo[1] + h / 2, hi[1], h) for z in np.arange(lo[2] + h / 2, hi[2], h)]
        pts = [p for p in pts if all(ins(ta, p, d) for d in DIRS)]
        votes = [sum(ins(tb, p, d) for d in DIRS) for p in pts]
        c = np.bincount(votes, minlength=5) if votes else np.zeros(5, int)
        P = np.array([p for p, v in zip(pts, votes) if v >= 3])
        print('PAIR', a.name[:50], '|', b.name[:40], 'pts', len(pts), 'votes', c.tolist(), 'cm3 4/4', round(c[4] * h ** 3 * 1e6, 2),
              '≥3/4', round((c[3] + c[4]) * h ** 3 * 1e6, 2), ('bb ' + str(P.min(0).round(3).tolist()) + str(P.max(0).round(3).tolist())) if len(P) else '', flush=True)
