"""Луч слева (x +) в точку (z, y): какие оболочки кузова и на каком x: python3 pickL.py <blend> z,y …"""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); D = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    me = o.data; M = o.matrix_world; V = [M @ v.co for v in me.vertices]; P = [tuple(p.vertices) for p in me.polygons]
    n = len(V); E = np.array([tuple(e.vertices) for e in me.edges]); k, L = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)), False)
    D.append((o.name, BVHTree.FromPolygons(V, P), P, L, np.array(V), [m.name if m else '-' for m in me.materials], [p.material_index for p in me.polygons]))
for a in sys.argv[2:]:
    z, y = map(float, a.split(',')); H = []
    for nm, T, P, L, V, mt, mi in D:
        x = 6.0
        for _ in range(6):
            h, nn, i, d = T.ray_cast(Vector((x, -z, y)), Vector((-1, 0, 0)))
            if h is None: break
            q = V[L == L[P[i][0]]]; lo, hi = q.min(0), q.max(0)
            H.append((h.x, nm[:34], 'оболочка %d: x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f' % (len(q), lo[0], hi[0], lo[2], hi[2], -hi[1], -lo[1]), 'нормаль x %.2f' % nn.x)); x = h.x - 2e-5
    H.sort(reverse=True); print('== z %.3f y %.3f' % (z, y))
    for h in H[:6]: print('   x %.4f' % h[0], *h[1:])
