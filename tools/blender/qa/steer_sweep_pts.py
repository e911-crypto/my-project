"""Пересечения звеньев рулевой трапеции по ходу (объём точками: луч + чётность, шаг 2,5 мм), левая сторона.
python3 steer_sweep_pts.py <сцена.blend>"""
import bpy, sys, math, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, __import__('os').path.dirname(__file__))
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
import steer_kin as kin
r = kin.Rig()
def bvh(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); bm.free(); return t
def inside(t, p):
    n = 0; q = Vector(p); d = Vector((1, 0.0123, 0.0071)).normalized()
    for _ in range(64):
        h = t.ray_cast(q, d)
        if h[0] is None: break
        n += 1; q = h[0] + d * 1e-5
    return n % 2 == 1
def bb(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return np.min(cs, 0), np.max(cs, 0)
def pv(a, b, h=0.0025):
    (a0, a1), (b0, b1) = bb(a), bb(b)
    lo, hi = np.maximum(a0, b0), np.minimum(a1, b1)
    if np.any(lo >= hi): return 0.0, None
    ta, tb = bvh(a), bvh(b); n = 0; acc = Vector()
    xs = [np.arange(lo[i] + h / 2, hi[i], h) for i in range(3)]
    if len(xs[0]) * len(xs[1]) * len(xs[2]) > 400000: h = h * 2; xs = [np.arange(lo[i] + h / 2, hi[i], h) for i in range(3)]
    for x in xs[0]:
        for y in xs[1]:
            for z in xs[2]:
                p = (x, y, z)
                if inside(ta, p) and inside(tb, p): n += 1; acc += Vector(p)
    return n * h ** 3 * 1e6, (kin.G(acc / n) if n else None)
KN = r.g['KN_L']; mov = r.g['TIE_L'] + r.g['ROD_L'] + r.g['BAR_L']
fork = [o for o in KN if o.name.split('@')[0] in ('lever', 'pin', 'boot', 'bushing')]
for d in (0, 5, 10, 15, 20, 25, 29, -5, -10, -15, -18.5):
    r.set(math.radians(d)); bpy.context.view_layer.update()
    for a in mov:
        for b in fork:
            (a0, a1), (b0, b1) = bb(a), bb(b)
            if np.any(np.maximum(a0, b0) >= np.minimum(a1, b1)): continue
            if not bvh(a).overlap(bvh(b)): continue
            v, c = pv(a, b)
            if v > 0.05: print('PV', d, a.name[:34], '|', b.name[:40], round(v, 2), 'cm3 at', tuple(round(t, 3) for t in c) if c else None, flush=True)
    print('ANG', d, 'done', flush=True)
