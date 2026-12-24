# where.py blend A_regex B_regex — центр вершин A внутри B (оси u, v, w)
import bpy, sys, re, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
ob = [o for o in bpy.data.objects if o.type == 'MESH']; A = [o for o in ob if re.search(sys.argv[2], o.name)]; B = [o for o in ob if re.search(sys.argv[3], o.name)]
def tree(o):
    me = o.data; me.calc_loop_triangles(); return BVHTree.FromPolygons([tuple(o.matrix_world @ v.co) for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles], all_triangles=True)
def inside(T, p):
    n = 0
    for d in ((0.31, 0.52, 0.79), (-0.6, 0.33, 0.72), (0.2, -0.9, 0.4)):
        d = Vector(d).normalized(); q = Vector(p); c = 0
        for _ in range(200):
            h = T.ray_cast(q, d)
            if h[0] is None: break
            c += 1; q = h[0] + d * 1e-6
        n += c % 2
    return n >= 2
for b in B:
    T = tree(b); bb = [b.matrix_world @ Vector(c) for c in b.bound_box]; lo = np.min(bb, 0); hi = np.max(bb, 0)
    for a in A:
        if a == b: continue
        P = np.array([(a.matrix_world @ v.co)[:] for v in a.data.vertices]); m = np.all((P > lo) & (P < hi), 1); I = [p for p in P[m] if inside(T, p)]
        if I:
            I = np.array(I); d = [T.find_nearest(Vector(p))[3] * 1000 for p in I]; j = int(np.argmax(d)); q = I * 1000; q = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1)
            print(a.name[:44], 'в', b.name[:44], 'точек', len(I), 'глубина %.2f' % max(d), 'в (%.1f, %.1f, %.1f)' % tuple(q[j]), 'рамка', np.round(q.min(0), 1), np.round(q.max(0), 1))
